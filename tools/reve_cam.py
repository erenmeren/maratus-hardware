#!/usr/bin/env python3
"""Reconstruct the release's Gerber copper independently of the PCB editor.

Run after reve_package.py and dock_panel.py. The order holds two jobs, the Core and the Dock's panel;
the Dock's single boards are checked too, but left out of the archive.
Beside each CPL lies one with the angles and centres of JLCPCB's part library (jlc_rotation.py). KiCad 10 CLI, gerbonara 1.6.3 and Shapely 2.2.
Only positive KiCad plots, through barrels and IPC-D-356A CUST 0 are supported.
"""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from math import hypot
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import warnings
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from gerbonara import ExcellonFile, GerberFile, MM
from gerbonara import graphic_primitives as gp
import shapely as sh

import jlc_rotation

ROOT = Path(__file__).resolve().parents[1]
FAB = ROOT / 'out/fab'
KIT = FAB / 'rev-e11'
JOBS = {'core': (8, 232, 0), 'dock-base': (4, 45, 0), 'dock-contact': (2, 0, 22)}
LOT = 5
UNIT = .00254  # IPC CUST 0, 0.0001 inch per count
# KiCad places the absolute mode command after the Excellon header.
warnings.filterwarnings('ignore', message='.*G90 header statement found after end of header',
                        category=SyntaxWarning)


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def shape(s):
    require(s.polarity_dark, 'Subtractive polarity needs sequential Gerber composition')
    if isinstance(s, gp.Circle):
        return sh.Point(s.x, s.y).buffer(s.r, quad_segs=32)
    if isinstance(s, gp.Line):
        return sh.LineString([(s.x1, s.y1), (s.x2, s.y2)]).buffer(s.width/2, quad_segs=32)
    poly = s.to_arc_poly()
    if any(a and a[0] is not None for a in poly.arc_centers):
        poly = poly.approximate_arcs(.00005)
    s = sh.Polygon(poly.outline)
    # KiCad encodes exclusions in pour outlines with zero-width return cuts.
    return s if s.is_valid else s.buffer(0)


def objects(z, name):
    reader = ExcellonFile if name.endswith('.drl') else GerberFile
    return reader.from_string(z.read(name).decode()).objects


def artwork(z, name):
    return [shape(p) for item in objects(z, name) for p in item.to_primitives(MM)]


def copper(z, board, layers):
    # No X2 net or component names used to join conductors.
    paths = [n for n in z.namelist() if '_Cu.' in n]
    cu = {int(re.search(rb'Copper,L(\d+),', z.read(n))[1]): n for n in paths}
    require(len(paths) == len(cu) == layers and set(cu) == set(range(1, layers+1)), 'Copper layers')
    plated, bare = [artwork(z, f'maratus-{board}-{t}.drl') for t in ('PTH', 'NPTH')]
    holes = sh.union_all(plated + bare)
    trees, rings = {}, defaultdict(list)
    for layer, path in sorted(cu.items()):
        body = sh.difference(sh.union_all(artwork(z, path), grid_size=1e-6), holes)
        islands = [s for s in sh.get_parts(body) if s.area > 1e-10]
        trees[layer] = index = sh.STRtree(islands)
        # A barrel connects only to copper touching its wall, with 0.1 µm numerical tolerance.
        for i, j in zip(*index.query(plated, predicate='dwithin', distance=.0001)):
            rings[i].append((layer, j))
        require(not index.query(bare, predicate='dwithin', distance=.0001).size,
                (board, layer, 'non-plated drill touches copper'))
    for i in range(len(plated)):
        require({n for n, _ in rings[i]} >= {1, layers}, (board, 'missing outer ring', i))
    return trees, rings, sh.STRtree(plated), sh.STRtree(bare)


def compare(points, trees, rings, plated, bare):
    parent = {}

    def root(k):
        while k in parent:
            k = parent[k]
        return k

    for entries in rings.values():
        for a in entries[1:]:
            x, y = root(a), root(entries[0])
            if x != y:
                parent[x] = y
    nets, physical, drills = {}, {}, set()
    pads = in_pad = 0
    require(any(r.split() == ['P', 'UNITS', 'CUST', '0'] for r in points), 'IPC units')
    for row in points:
        typ = row[:3]
        if typ != '999' and row.startswith(('1', '2', '3')):
            require(typ in ('317', '327', '367'), ('Unsupported IPC feature', row))
        else:
            continue
        net = row[3:20].strip()
        if net == 'N/C':
            net = (row[20:26].strip(), row[27:31].strip())
        layer = int(row[39:41])
        pos = sh.Point(int(row[42:49])*UNIT, int(row[50:57])*UNIT)
        if typ in ('317', '367'):
            tree = plated if typ == '317' else bare
            i, = tree.query(pos, predicate='intersects')
            obj = tree.geometries[i]
            x1, y1, x2, y2 = obj.bounds
            require(pos.distance(obj.centroid) < .002 and
                    abs(min(x2-x1, y2-y1) - int(row[33:37])*UNIT) < .002, ('Drill mismatch', row))
            require((typ, i) not in drills, ('Repeated hole', row))
            drills.add((typ, i))
            if typ == '367':
                continue
            key = root(rings[i][0])
        else:
            pads += 1
            hits = trees[layer].query(pos, predicate='intersects')
            if len(hits):
                j, = hits
                key = root((layer, j))
            else:
                via, = plated.query(pos, predicate='intersects')
                require(any(n == layer for n, _ in rings[via]), ('Missing via pad', row))
                key = root(rings[via][0])
                in_pad += 1
        require(nets.setdefault(net, key) == key, ('Open circuit', row))
        require(physical.setdefault(key, net) == net, ('Short circuit', physical[key], row))
    require(len(drills) == len(plated) + len(bare), 'Drill(s) absent from IPC data')
    floating = [(n, i) for n, t in trees.items() for i in range(len(t)) if root((n, i)) not in physical]
    require(not floating, ('Unassigned copper', floating[:5]))
    return pads, len(drills), len(nets), in_pad


def negative_cases(points, data):
    # Replace the expected net of one connected GND land, then attach a
    # GND land to 3V3 in the test list only. Both errors must be caught.
    for before, after, expected in [('GND', 'OPEN_PROBE', 'Short circuit'),
                                    ('GND', '3V3', 'Open circuit')]:
        i = max(i for i, row in enumerate(points) if row.startswith('327'+before+' '))
        bad = points.copy()
        bad[i] = bad[i][:3] + after.ljust(17) + bad[i][20:]
        try:
            compare(bad, *data)
        except ValueError as e:
            require(e.args[0][0] == expected, (before, e))
        else:
            raise ValueError(f'Failed to detect {expected}')


def lands(z, side, kind):
    file, = [n for n in z.namelist() if f'-{side}_{kind}.' in n]
    result = defaultdict(list)
    for item in objects(z, file):
        if not isinstance(item.attrs, dict):
            continue
        tag = item.attrs.get('.P') or item.attrs.get('.C')
        if tag:
            result[tag[0]].append(sh.union_all([shape(p) for p in item.to_primitives(MM)],
                                                grid_size=.000001))
    return result


def stencil(z, side, expected):
    cu, mask, paste = [lands(z, side, kind) for kind in ('Cu', 'Mask', 'Paste')]
    require(set(paste) == expected, ('Paste population', side, set(paste) ^ expected))
    fractions = []
    for ref, openings in paste.items():
        exposed = sh.union_all(cu[ref]).intersection(sh.union_all(mask[ref]))
        for aperture in openings:
            fractions.append((aperture.intersection(exposed).area / aperture.area, ref))
    # Project screen, not a solder-print quality guarantee.
    worst = min(fractions)
    require(worst[0] >= .99, ('Aperture outside exposed lands', side, worst))
    return len(fractions), worst[0]


def orientations(board, points, cpl, parts, writer):
    # Reference dot in IPC coordinates, compared with the side and centre
    # exported for pick and place. No vendor machine rotation convention assumed.
    count = 0
    for r in cpl:
        ref = r['Designator']
        if not re.fullmatch(r'(U|J|BZ|D|Q|Y|LS)\d+K?|C104K', ref):         # C104K: polymer capacitor, pin 1 is plus; LS701: the speaker's plus
            continue
        pin = 'A1' if ref == 'J1' else '1'
        row, = [ln for ln in points if ln.startswith('327') and ln[20:26].strip() == ref
                and ln[27:31].strip() == pin]
        side = 'top' if row[39:41] == '01' else 'bottom'
        require(side == r['Layer'], (board, ref, 'wrong face'))
        x, y = int(row[42:49])*UNIT, int(row[50:57])*UNIT
        dx, dy = x-float(r['Mid X']), y-float(r['Mid Y'])
        require(hypot(dx, dy) > .05, ('Pin marker at centroid', board, ref))
        writer.writerow([board, side, ref, parts[ref]['MPN'], pin, r['Mid X'], r['Mid Y'],
                         f'{x:.3f}', f'{y:.3f}', f'{dx:+.3f}', f'{dy:+.3f}'])
        count += 1
    return count


def table(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def schematic(board, points):
    # Compare against the schematic, including repeated thermal pad numbers.
    # IPC exports upper-case net aliases and KiCad escapes slashes in pin names.
    with TemporaryDirectory() as tmp:
        xml = Path(tmp)/'nets.xml'
        subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                        '-o', xml, ROOT/'hardware'/board/f'maratus-{board}.kicad_sch'], check=True)
        expected = {(pad.get('ref'), pad.get('pin')): net.get('name').upper()
                    for net in ET.parse(xml).findall('nets/net') for pad in net.findall('node')}
    aliases = {s.split()[1][5:]:s.split(maxsplit=2)[2].strip().upper()
               for s in points if s.startswith('P  NNAME')}
    seen = set()
    for row in points:
        if not row.startswith(('317', '327')) or row[20:26].strip() == 'VIA':
            continue
        key = row[20:26].strip(), row[27:31].strip()
        net = row[3:20].strip()
        full = aliases.get(net, net).replace('{SLASH}', '/')
        require(full == expected.get(key), (board, key, full, expected.get(key)))
        seen.add(key)
    require(seen == set(expected), (board, 'missing pins', expected.keys() - seen))
    print(f'PASS {board} / {len(seen)} unique pad identifiers checked against schematic.')


def inspect(board, folder, pin_table):
    prefix = 'maratus-' + board
    dest = folder / board
    dest.mkdir()
    ipc = dest / (prefix + '.d356')
    subprocess.run(['kicad-cli', 'pcb', 'export', 'ipcd356', '-o', ipc,
                    ROOT / 'hardware' / board / (prefix+'.kicad_pcb')], check=True,
                   stdout=subprocess.DEVNULL)
    points = ipc.read_text().splitlines()
    schematic(board, points)
    layers, front, back = JOBS[board]
    parts = {r['ref']: r for r in table(KIT/'assembly.csv') if r['board'] == board and r['fit'] == 'SMT'}
    for suffix in (['gerber.zip', 'bom.csv', 'cpl.csv']):
        filename = f'{prefix}-{suffix}'
        (dest/filename).write_bytes((KIT/board/filename).read_bytes())
    with ZipFile(dest / f'{prefix}-gerber.zip') as z:
        physical = copper(z, board, layers)
        pads, drills, nets, via = compare(points, *physical)
        print(f'PASS {board} / {layers} layers / {pads} SMD test lands ({via} centres over plated holes) '
              f'/ {drills} plated and unplated drills / {nets} electrical groups including isolated lands.')
        print('No opens, shorts, unmatched drills or unassigned islands in the reconstructed copper.')
        if board == 'core':
            negative_cases(points, physical)
            print('PASS two corrupted IPC copies rejected. Separate short and open comparison failures.')
        cpl = table(dest / f'{prefix}-cpl.csv')
        bom = table(dest / f'{prefix}-bom.csv')
        placed = Counter((r['Designator'], r['Layer']) for r in cpl)
        require(placed == Counter((ref, 'top' if r['side'] == 'front' else 'bottom')
                                  for ref, r in parts.items()), ('CPL mismatch', board))
        require(Counter((ref, r['Comment'], r['LCSC Part #']) for r in bom for ref in r['Designator'].split(','))
                == Counter((ref, r['MPN'], r['LCSC']) for ref, r in parts.items()), ('BOM mismatch', board))
        for side, label, qty in [('F', 'top', front), ('B', 'bottom', back)]:
            population = {ref for ref, face in placed if face == label}
            require(len(population) == qty, ('Unexpected placement count', board, side))
            if qty:
                n, worst = stencil(z, side, population)
                print(f'PASS {board} {label} / {qty} placements / {n} apertures / '
                      f'minimum overlap with intended exposed lands {worst:.3%}.')
        count = orientations(board, points, cpl, parts, pin_table)
        print(f'PASS {count} pin-reference coordinates matched to pick-and-place faces. Review supplier preview.')


def panel(folder, pin_table):
    """The Dock's two boards in one panel: copper against IPC, IPC against the single boards' nets, BOM and CPL against their parts."""
    board, prefix = 'dock-panel', 'maratus-dock-panel'
    dest = folder / board
    dest.mkdir()
    for suffix in ('-gerber.zip', '-bom.csv', '-cpl.csv', '.d356'):
        (dest/(prefix+suffix)).write_bytes((FAB/board/(prefix+suffix)).read_bytes())
    points = (dest/(prefix+'.d356')).read_text().splitlines()
    full = {s.split()[1][5:]: s.split(maxsplit=2)[2].strip() for s in points if s.startswith('P  NNAME')}
    have = {}
    for row in points:
        if row.startswith(('317', '327')) and row[20:26].strip() != 'VIA' and not row[20:26].strip().startswith('FID'):
            net = row[3:20].strip()
            have.setdefault(full.get(net, net).upper(), set()).add((row[20:26].strip(), row[27:31].strip()))
    want = set()
    for name, tail in (('dock-base', ''), ('dock-contact', 'K')):
        with TemporaryDirectory() as tmp:
            xml = Path(tmp)/'nets.xml'
            subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', xml,
                            ROOT/'hardware'/name/f'maratus-{name}.kicad_sch'], check=True, stdout=subprocess.DEVNULL)
            want |= {frozenset((n.get('ref')+tail, n.get('pin')) for n in net.findall('node')) for net in ET.parse(xml).findall('nets/net')}
    groups = {frozenset(v) for n, v in have.items() if n != 'N/C'}
    loose = {frozenset([p]) for p in have.get('N/C', ())}
    require(groups | loose == want, ('Panel nets differ from the two schematics', (groups | loose) ^ want))
    print(f'PASS {board} / the pins of {len(want)} nets grouped as in the two schematics.')
    parts = {r['ref'] + ('K' if r['board'] == 'dock-contact' else ''): {**r, 'side': 'front'} for r in table(KIT/'assembly.csv')
             if r['board'] in ('dock-base', 'dock-contact') and r['fit'] == 'SMT'}
    cpl, bom = table(dest/f'{prefix}-cpl.csv'), table(dest/f'{prefix}-bom.csv')
    require(Counter((r['Designator'], r['Layer']) for r in cpl) == Counter((ref, 'top') for ref in parts), 'Panel CPL')
    require(Counter((ref, r['Comment'], r['LCSC Part #']) for r in bom for ref in r['Designator'].split(','))
            == Counter((ref, r['MPN'], r['LCSC']) for ref, r in parts.items()), 'Panel BOM')
    with ZipFile(dest/f'{prefix}-gerber.zip') as z:
        pads, drills, nets, via = compare(points, *copper(z, board, 4))
        print(f'PASS {board} / 4 layers / {pads} SMD test lands / {drills} plated and unplated drills / {nets} electrical groups. No opens or shorts.')
        n, worst = stencil(z, 'F', set(parts))
        print(f'PASS {board} top / {len(cpl)} placements / {n} apertures / minimum overlap with intended exposed lands {worst:.3%}.')
    print(f'PASS {orientations(board, points, cpl, parts, pin_table)} pin-reference coordinates on the panel.')


def build(folder):
    with (folder/'pin-reference.csv').open('w', newline='') as stream:
        pin_table = csv.writer(stream, lineterminator='\n')
        pin_table.writerow(['board','side','ref','MPN','pin','CPL X mm','CPL Y mm',
                            'reference X mm','reference Y mm','delta X mm','delta Y mm'])
        inspect('core', folder, pin_table)
        for board in ('dock-base', 'dock-contact'):
            with TemporaryDirectory(dir=FAB) as tmp, (Path(tmp)/'pins.csv').open('w') as other:
                inspect(board, Path(tmp), csv.writer(other))
        panel(folder, pin_table)
    for job in ('core', 'dock-panel'):
        name = folder/job/f'maratus-{job}'
        jlc_rotation.convert(*(Path(f'{name}-{x}.csv') for x in ('cpl', 'bom', 'cpl-jlcpcb')))
    (folder/'FABRICATION.md').write_bytes((KIT/'FABRICATION.md').read_bytes())
    print('Numerical screen only. Circular facets approximated, slot centre and minimum diameter checked.')
    print('No assessment of actual plating, solder transfer or in-service behaviour. JLCPCB rotations as in hardware/inputs/jlcpcb-rotation.csv.')


def publish(folder):
    output = FAB / f'maratus-rev-e11-{LOT}sets.zip'
    files = {p.relative_to(folder).as_posix():p.read_bytes() for p in sorted(folder.rglob('*')) if p.is_file()}
    files['SHA256SUMS'] = ''.join(f'{sha256(d).hexdigest()}  {n}\n' for n,d in files.items()).encode()
    tmp = folder.parent / output.name
    with ZipFile(tmp, 'w', ZIP_DEFLATED) as z:
        for name, data in files.items():
            require(data, f'Empty entry {name}')
            z.writestr(name, data)
    with ZipFile(tmp) as z:
        require({n:z.read(n) for n in z.namelist()} == files, 'Final pack verification')
    tmp.replace(output)
    print('Verified package', output.name, sha256(output.read_bytes()).hexdigest())


if __name__ == '__main__':
    for root, f in [(ROOT,'reports/rev-e/boards.sha256'), (ROOT,'reports/rev-e/inputs.sha256'),
                    (KIT,'SHA256SUMS')]:
        subprocess.run(['sha256sum','--quiet','-c',f], cwd=root, check=True)
    require((ROOT/'reports/rev-e/FABRICATION.md').read_bytes() == (KIT/'FABRICATION.md').read_bytes(),
            'Refresh the release before running CAM tests')
    with TemporaryDirectory(dir=FAB) as tmp:
        work = Path(tmp)/'pilot'
        work.mkdir()
        build(work)
        publish(work)
