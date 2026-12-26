#!/usr/bin/env python3
"""Release the verified boards, Core E5 and Dock E10, with assembly and print set."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FAB = ROOT / 'out/fab/rev-e'
REPORT = ROOT / 'reports/rev-e'
JOBS = {'core': (8, 1.2), 'dock-base': (4, 1.6), 'dock-contact': (2, 1.6)}
PASTE = 'maratus-core-F_Paste.gtp'
BACK_PASTE = 'maratus-core-B_Paste.gbp'


def validate():
    for manifest in (REPORT / 'boards.sha256', REPORT / 'inputs.sha256',
                     REPORT / 'mechanical.sha256', FAB / 'preview.sha256'):
        subprocess.run(['sha256sum', '--quiet', '-c', manifest], cwd=ROOT, check=True)
    result = subprocess.check_output([sys.executable, ROOT / 'tools/reve_checks.py'], cwd=ROOT)
    if result != (REPORT / 'revision.txt').read_bytes():
        raise ValueError('Regenerate the revision checks before packing')
    for name in ('assembly.csv', 'manual.csv'):
        if (REPORT / name).read_bytes() != (FAB / name).read_bytes():
            raise ValueError(f'Stale {name}')
    with (REPORT / 'assembly.csv').open() as f:
        required = {(r['LCSC'], r['MPN']) for r in csv.DictReader(f) if r['fit'] != 'DNP' and r['LCSC']}
    with (REPORT / 'sourcing.csv').open() as f:
        if required != {(r['JLC'], r['MPN']) for r in csv.DictReader(f)}:
            raise ValueError('Refresh sourcing.csv for the actual fitted codes')
    with (FAB / 'maratus-core-bom.csv').open() as f:
        item, = [r for r in csv.DictReader(f) if 'R709' in r['Designator'].split(',')]
        if (item['Comment'], item['LCSC Part #']) != ('TNPW04023K92BEED', 'C4000048'):
            raise ValueError('Stale R709 in the assembly BOM')


def gerbers(board, dest):
    # The raw KiCad files are retained as evidence. Only the released Core
    # top stencil uses the geometrically verified, populated-only openings.
    prefix = f'maratus-{board}'
    name = prefix + '-gerber.zip'
    with ZipFile(FAB / name) as src:
        members = {n: src.read(n) for n in src.namelist()}
        if len(members) != len(src.namelist()):
            raise ValueError(f'Duplicate entry in {name}')
    jobname = prefix + '-job.gbrjob'
    job = json.loads(members[jobname])
    spec = job['GeneralSpecs']
    expected = {f['Path'] for f in job['FilesAttributes']} | {jobname, prefix+'-NPTH.drl', prefix+'-PTH.drl'}
    if (spec['LayerNumber'], spec['BoardThickness']) != JOBS[board] or expected != members.keys():
        raise ValueError(f'Unexpected layers, stack or drill files in {name}')
    if board == 'core':
        if PASTE not in members:
            raise ValueError('Core top paste layer missing')
        members[PASTE] = (FAB / 'maratus-core-fitted-F_Paste.gtp').read_bytes()
        # The Core's back is soldered by hand: no back stencil for the factory.
        del members[BACK_PASTE]
        job['FilesAttributes'] = [f for f in job['FilesAttributes'] if f['Path'] != BACK_PASTE]
        members[jobname] = json.dumps(job, indent=2).encode()
    output = dest / name
    with ZipFile(output, 'w', ZIP_DEFLATED) as z:
        for key, data in members.items():
            if not data:
                raise ValueError(f'Empty CAM layer {key}')
            z.writestr(key, data)
    with ZipFile(output) as z:
        if {n: z.read(n) for n in z.namelist()} != members:
            raise ValueError(f'CAM archive verification failed for {name}')


def archive(folder, output):
    files = {p.relative_to(folder).as_posix(): p for p in sorted(folder.rglob('*')) if p.is_file()}
    sums = []
    with ZipFile(output, 'w', ZIP_DEFLATED) as z:
        for name, path in files.items():
            data = path.read_bytes()
            if not data:
                raise ValueError(f'Empty file {name}')
            z.writestr(name, data)
            sums.append(f'{sha256(data).hexdigest()}  {name}\n')
        z.writestr('SHA256SUMS', ''.join(sums))
    with ZipFile(output) as z:
        if z.testzip() is not None or any(z.read(k) != v.read_bytes() for k, v in files.items()):
            raise ValueError(f'ZIP integrity failure in {output.name}')
    (folder / 'SHA256SUMS').write_text(''.join(sums))


def assemble(stage):
    for name in ('CAM.md', 'FABRICATION.md', 'sourcing.csv', 'assembly.csv', 'manual.csv'):
        shutil.copyfile(REPORT / name, stage / name)
    drawings = stage / 'schematics'
    drawings.mkdir()
    for name in JOBS:
        prefix = f'maratus-{name}'
        pdf = drawings / f'{prefix}-rev-e10.pdf'
        subprocess.run(['kicad-cli', 'sch', 'export', 'pdf', '-o', pdf,
                        ROOT / 'hardware' / name / f'{prefix}.kicad_sch'], check=True)
        dest = stage / name
        dest.mkdir()
        gerbers(name, dest)
        for suffix in ('bom.csv', 'cpl.csv'):
            shutil.copy(FAB / f'{prefix}-{suffix}', dest)
    (stage / 'model').mkdir()
    shutil.copyfile(ROOT / 'mechanical/dock-lens-tile/maratus-dock-lens-tile-assembly.step',
                    stage / 'model/maratus-rev-e.step')
    checks = stage / 'checks'
    checks.mkdir()
    print_log = subprocess.check_output([sys.executable, ROOT / 'tools/print_set.py', stage / 'print'])
    (checks / 'print.txt').write_bytes(print_log)
    for test in ('revision', 'keying', 'mesh', 'checks', 'mechanical', 'layout', 'factory',
                 'dfm', 'delta', 'handoff', 'power', 'light', 'dock-paths', 'sections', 'housing', 'flash'):
        shutil.copy(REPORT / f'{test}.txt', checks)


def package():
    validate()
    root = FAB.parent
    # Isolate the release from stale drawings, extra STLs or old Gerbers.
    with TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / 'rev-e10'
        stage.mkdir()
        assemble(stage)
        output = Path(tmp) / 'maratus-rev-e10.zip'
        archive(stage, output)
        for p in stage.rglob('*'):
            if p.is_file():
                dest = root / 'rev-e10' / p.relative_to(stage)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, dest)
        shutil.copyfile(stage / 'checks/print.txt', REPORT / 'print.txt')
        output.replace(root / output.name)
    print(root / output.name)


if __name__ == '__main__':
    package()
