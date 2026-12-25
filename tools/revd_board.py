"""Build the three boards from netlists, library footprints and versioned geometric constraints.

Run one board per process because KiCad project state and sch.PROJECT are global.
Coordinates are in mm. The outlines contain stackups, artwork, mounting holes,
keep-outs and unfilled zone definitions only. Never copy routed boards as inputs.
"""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid
import pcbnew as k

import pcb
import sch

LAYOUT = Path(__file__).parent / 'layout'
BOARDS = ['core', 'dock-base', 'dock-contact']


def rows(path):
    for line in path.read_text().splitlines():
        fields = line.partition('#')[0].split()
        if fields:
            yield fields


def point(x, y):
    # pcbnew.FromMM truncates floating-point values such as 64.819999 by 1 nm.
    return k.VECTOR2I(round(float(x)*1e6), round(float(y)*1e6))


def stable_id(obj, key):
    # Avoid thousands of incidental UUID changes in the Gerber review diff.
    obj.SetUuidDirect(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL, 'maratus/pcb/' + key))))


def route(b, source):
    for net, layer, width, x, y, *end in rows(source):
        if not b.FindNet(net):
            raise ValueError(f'{source}: unknown net {net}')
        if layer == 'via':
            drill, = end
            t = k.PCB_VIA(b)
            t.SetLayerPair(k.F_Cu, k.B_Cu)
            t.SetPosition(point(x, y))
            t.SetDrill(round(float(drill)*1e6))
        else:
            t = k.PCB_TRACK(b)
            index = b.GetLayerID(layer)
            if index < 0 or not b.IsLayerEnabled(index):
                raise ValueError(layer)
            t.SetLayer(index)
            t.SetStart(point(x, y))
            t.SetEnd(point(*end))
        t.SetWidth(round(float(width)*1e6))
        t.SetNet(b.FindNet(net))
        stable_id(t, '/'.join((source.stem, net, layer, width, x, y, *end)))
        b.Add(t)


def build(name, target, place_only=False):
    if name != 'core':
        import dock_sch
        dock_sch.use(name)
    source = LAYOUT / name
    comps, nets = pcb.read_netlist()
    shutil.copyfile(source.with_suffix('.outline'), target)
    b = k.LoadBoard(str(target))
    for net in nets:
        if not b.FindNet(net):
            b.Add(k.NETINFO_ITEM(b, net))
    pos, back, solid = {}, set(), {}
    for ref, x, y, angle, side, connections in rows(source.with_suffix('.place')):
        if ref in pos or side not in ('F', 'B'):
            raise ValueError(ref)
        pos[ref] = float(x), float(y), float(angle)
        if side == 'B':
            back.add(ref)
        if connections != '-':
            solid[ref] = connections.split(',')
    if set(pos) != set(comps):
        raise ValueError(f'placement / schematic mismatch {pos.keys() ^ comps.keys()}')
    fps = {ref: pcb.load_footprint(c['fp']) for ref, c in comps.items()}
    pcb.populate(b, fps, comps, nets, pos, None, back)
    for ref, f in fps.items():
        key = f'{name}/{ref}'
        f.SetPosition(point(*pos[ref][:2]))
        stable_id(f, key)
        for kind, items in [('graphic', f.GraphicalItems()), ('pad', f.Pads()), ('field', f.GetFields())]:
            for i, item in enumerate(items):
                stable_id(item, f'{key}/{kind}/{i}')
    for ref, numbers in solid.items():
        for number in numbers:
            for pad in fps[ref].Pads():
                if pad.GetNumber() == number:
                    pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
    if name == 'core':
        # L5 carries the local supply. L6 stays continuous beneath it.
        zone = pcb.zone(b, 'PHY_3V3', k.In4_Cu, polys=[[(52.8, 11.7), (72.2, 11.7), (72.2, 22.4), (65.25, 22.4), (65.25, 36.5), (52.8, 36.5)]],
                        priority=3, name='PHY supply')
        zone.SetPadConnection(k.ZONE_CONNECTION_FULL)
        stable_id(zone, 'core/PHY_3V3')
    if name == 'dock-base':
        for layer in (k.In1_Cu, k.In2_Cu):
            zone = pcb.zone(b, 'GND', layer, (0, 0, 46.2, 53.7), name='GND reference')
            zone.SetPadConnection(k.ZONE_CONNECTION_FULL)
        zone = pcb.zone(b, 'VIN', k.In2_Cu, (0, 0, 21.4, 24.9), priority=2, name='VBUS')
        zone.SetPadConnection(k.ZONE_CONNECTION_FULL)
        zone = pcb.zone(b, '/dock-base/VSAFE', k.In2_Cu, (10.6, 14., 21.4, 20.54), priority=3, name='Protected 5 V')
        zone.SetPadConnection(k.ZONE_CONNECTION_FULL)
        for z in b.Zones():
            stable_id(z, f'{name}/{z.GetLayer()}/{z.GetNetname()}')
    if not place_only:
        route(b, source.with_suffix('.routes'))
    if not k.SaveBoard(str(target), b):
        raise RuntimeError(target)
    return b


def generate(name, action):
    root = sch.ROOT / 'hardware'
    folder = root / name
    filename = f'maratus-{name}.kicad_pcb'
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / name
        d.mkdir()
        (d.parent / 'lib').symlink_to(root / 'lib')
        target = d / filename
        build(name, target, action == 'place')
        # Restore project-specific design rules after pcbnew writes its defaults.
        for path in folder.iterdir():
            if path.suffix in ('.kicad_sch', '.kicad_pro', '.kicad_dru') or path.name.endswith('-lib-table'):
                shutil.copy(path, d)
        if action != 'place':
            out = sch.ROOT / 'out/revd'
            out.mkdir(parents=True, exist_ok=True)
            subprocess.run(['kicad-cli', 'pcb', 'drc', '--schematic-parity', '--all-track-errors',
                            '--refill-zones', '--save-board', '--exit-code-violations', '--severity-all',
                            '-o', str(out / f'build-{name}.rpt'), str(target)], check=True)
        else:
            folder = pcb.OUT
            print('Unrouted placement preview in', folder)
        shutil.copyfile(target, folder / filename)


def main(boards):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', default='finish', choices=['place', 'route', 'finish', 'fab'])
    args = parser.parse_args()
    for board in boards:
        subprocess.run(['python3', __file__, board, args.action], check=True)
    if args.action == 'fab':
        subprocess.run(['python3', str(Path(__file__).with_name('verify_revd.py'))], check=True)


if __name__ == '__main__':
    import sys
    generate(sys.argv[1], sys.argv[2])
