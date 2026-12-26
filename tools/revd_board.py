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
# Switching node of a Dock converter, from its SW pin to the coil and the bootstrap capacitor.
SW = [(15.62, 6.3), (16.5, 6.3), (16.7, 6.5), (18.15, 6.5), (18.15, 9.5), (14.1, 9.5), (14.1, 8.4), (15.62, 8.4)]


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
        # The input and the two converters: copper areas on the front, ground round them on both sides.
        for layer in (k.F_Cu, k.B_Cu):
            zone = pcb.zone(b, 'GND', layer, name='GND power',
                            polys=[[(0, 0), (23.6, 0), (23.6, 17), (28.8, 17), (28.8, 41), (13.6, 41), (13.6, 20), (0, 20)]])
            zone.SetPadConnection(k.ZONE_CONNECTION_THT_THERMAL)
        for net, layer, name_, polys in (
                ('VBUS_9V', k.F_Cu, '9 V from the socket', [
                    [(6.1, 6.3), (8.1, 6.3), (8.1, 7.8), (10.25, 7.8), (10.25, 8.5), (10.7, 8.5), (10.7, 9.0), (10.3, 9.0), (10.3, 12.0), (9.4, 13.3),
                     (8.75, 13.3), (8.75, 9.7), (8.3, 9.3), (8.3, 8.9), (6.1, 8.9)]]),
                ('VBUS_9V', k.B_Cu, '9 V from the socket', [
                    [(8.7, 10.8), (10.4, 10.8), (10.4, 12.1), (8.7, 12.1)]]),
                ('9V_SW', k.F_Cu, '9 V behind the switch', [
                    [(13.1, 6.4), (16.95, 6.4), (16.95, 7.75), (18.0, 7.75), (18.0, 8.12), (13.6, 8.12), (13.6, 8.45), (12.7, 8.45), (12.7, 8.05), (13.1, 7.6)]]),
                ('9V_SW', k.F_Cu, '9 V at the LED converter', [
                    [(14.0, 24.6), (15.3, 24.6), (15.3, 26.5), (17.45, 26.5), (17.45, 27.65), (18.5, 27.65), (18.5, 28.02), (14.0, 28.02)]]),
                ('9V_SW', k.B_Cu, '9 V to the LED converter', [
                    [(13.0, 6.5), (16.1, 6.5), (16.1, 7.9), (15.4, 8.6), (15.4, 28.0), (14.0, 28.0), (14.0, 21.3), (12.0, 19.3), (12.0, 12.2), (13.0, 11.2)]]),
                ('CORE_SW', k.F_Cu, 'Core SW', [[(x + 3.2, y + 2) for x, y in SW]]),
                ('LED_SW', k.F_Cu, 'LED SW', [[(x + 3.7, y + 21.9) for x, y in SW]]),
                ('5V_DOCK', k.F_Cu, '5.1 V', [
                    [(15.3, 13.6), (23.2, 13.6), (23.2, 17.4), (29.0, 17.4), (29.0, 22.0), (25.25, 22.0), (25.25, 19.6), (19.8, 19.6), (19.8, 17.1), (15.3, 17.1)]]),
                ('5V_LED', k.F_Cu, '5.1 V LEDs', [
                    [(17.7, 33.5), (24.0, 33.5), (24.0, 24.2), (20.6, 24.2), (20.6, 19.9), (23.0, 19.9), (23.0, 22.3), (26.2, 22.3), (26.2, 37.0), (17.7, 37.0)]])):
            zone = pcb.zone(b, '/dock-base/' + net, layer, priority=3, name=name_, polys=polys)
            zone.SetPadConnection(k.ZONE_CONNECTION_THT_THERMAL)
        for z in b.Zones():
            stable_id(z, f'{name}/{z.GetLayer()}/{z.GetZoneName()}')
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
