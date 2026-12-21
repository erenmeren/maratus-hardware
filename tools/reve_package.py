#!/usr/bin/env python3
"""Build a local prototype preview after the board, CAD and evidence checks."""
from hashlib import sha256
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FAB = ROOT / 'out/fab/rev-e'
REPORT = ROOT / 'reports/rev-e'


def package():
    for manifest in (REPORT / 'boards.sha256', REPORT / 'inputs.sha256',
                     REPORT / 'mechanical.sha256', FAB / 'preview.sha256'):
        subprocess.run(['sha256sum', '--quiet', '-c', manifest], cwd=ROOT, check=True)
    subprocess.run(['python3', ROOT / 'tools/reve_checks.py'], cwd=ROOT, check=True)
    files = {name: REPORT / name for name in ('CAM.md', 'sourcing.csv', 'contact-map.svg', 'assembly.csv', 'manual.csv')}
    drawings = FAB / 'schematics'
    drawings.mkdir(exist_ok=True)
    for name in ('core', 'dock-base', 'dock-contact'):
        prefix = f'maratus-{name}'
        pdf = drawings / f'{prefix}-rev-e.pdf'
        subprocess.run(['kicad-cli', 'sch', 'export', 'pdf', '-o', pdf,
                        ROOT / 'hardware' / name / f'{prefix}.kicad_sch'], check=True)
        files[f'schematics/{pdf.name}'] = pdf
        for suffix in ('gerber.zip', 'bom.csv', 'cpl.csv'):
            if name == 'dock-contact' and suffix != 'gerber.zip':
                continue
            cam = FAB / f'{prefix}-{suffix}'
            files[f'{name}/{cam.name}'] = cam
    paste = FAB / 'maratus-core-fitted-F_Paste.gtp'
    files[f'stencil/{paste.name}'] = paste
    for part in ('drawer','shell','plate','contacts-print'):
        stl = ROOT / 'mechanical/dock' / f'maratus-rev-e-{part}.stl'
        files[f'print/{stl.name}'] = stl
    files['model/maratus-rev-e.step'] = ROOT / 'mechanical/dock-lens-tile/maratus-dock-lens-tile-assembly.step'
    for test in ('revision','keying','mesh','checks','mechanical','layout','factory','dfm','delta'):
        files[f'checks/{test}.txt'] = REPORT / f'{test}.txt'
    output = FAB.parent / 'maratus-rev-e-prototype.zip'
    hashes = []
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        for name, path in sorted(files.items()):
            data = path.read_bytes()
            if not data:
                raise ValueError(path)
            archive.writestr(name, data)
            hashes.append(f'{sha256(data).hexdigest()}  {name}\n')
        archive.writestr('SHA256SUMS', ''.join(hashes))
    with ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError('ZIP integrity failure')
    print(output)


if __name__ == '__main__':
    package()
