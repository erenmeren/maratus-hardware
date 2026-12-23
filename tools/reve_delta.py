"""Optional comparison to the parent design, requires Rev E1 in the local Git history."""
from collections import Counter
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from reve_checks import ROOT, board, k, require

BASE = 'a96512709f38ed30de78e5fab7f2f4e734251b7c'
LIGHT = {'J4', 'U18', 'R710', 'R711', 'C705', 'C706', 'C707'}
RENAMED = {'/p4-core/TP_GPIO33': '/LIGHT_DATA'}      # E1's spare GPIO, now the light line's data


def footprints(b):
    return {f.GetReference(): (f.GetValue(), f.GetFPIDAsString(), f.GetOrientationDegrees(),
                               tuple(f.GetPosition()), f.IsFlipped(), f.IsDNP())
            for f in b.GetFootprints()}


def pinmap(b):
    return Counter((f.GetReference(), p.GetNumber(), RENAMED.get(p.GetNetname(), p.GetNetname()))
                   for f in b.GetFootprints() for p in f.Pads())


def tracks(b):
    return Counter((RENAMED.get(t.GetNetname(), t.GetNetname()), b.GetLayerName(t.GetLayer()), tuple(t.GetStart()), tuple(t.GetEnd()),
                    t.GetWidth(k.F_Cu) if isinstance(t, k.PCB_VIA) else t.GetWidth(),
                    t.GetDrillValue() if isinstance(t, k.PCB_VIA) else 0) for t in b.GetTracks())


def parent(name):
    return subprocess.check_output(['git', 'show', f'{BASE}:hardware/{name}/maratus-{name}.kicad_pcb'], cwd=ROOT)


def core():
    with TemporaryDirectory() as path:
        before = Path(path) / 'maratus-core.kicad_pcb'
        before.write_bytes(parent('core'))
        old, new = k.LoadBoard(str(before)), board('core')
    a, b = footprints(old), footprints(new)
    delta = {r for r in a.keys() | b.keys() if a.get(r) != b.get(r)}
    require(delta == LIGHT | {'TP219'} and a['TP219'][1:] == b['TP219'][1:], delta)
    removed, added = pinmap(old) - pinmap(new), pinmap(new) - pinmap(old)
    require(not removed and {r for r, _, _ in added} == LIGHT, (removed, added))
    gone, drawn = tracks(old) - tracks(new), tracks(new) - tracks(old)
    # U9 to TP103, 0.3 mm before and 0.5 mm now, is the only copper of E1 that changed
    require(gone.total() == 2 and all(g[0] == 'V_ACC' and g[4] == 300000 and (*g[:4], 500000, g[5]) in drawn for g in gone), gone)
    nets = {d[0] for d in drawn}
    require(nets == {'GND', '3V3', 'V_ACC', '/LIGHT_DATA', '/misc/LIGHT_5V', '/misc/LIGHT_DOUT'}, nets)
    print('PASS core. E1 parts, places and pad nets unchanged, TP_GPIO33 is now LIGHT_DATA. New parts', *sorted(LIGHT))
    print('  Two V_ACC tracks widened from 0.3 to 0.5 mm, no other E1 track or via changed. New tracks and vias',
          drawn.total() - 2, 'on', *sorted(nets))


if __name__ == '__main__':
    print('Rev E1 baseline', BASE, 'compared with saved PCB files. Zone fills and graphics excluded.')
    core()
    for name in ('dock-base', 'dock-contact'):
        require(parent(name) == (ROOT / f'hardware/{name}/maratus-{name}.kicad_pcb').read_bytes(), name)
        print(f'PASS {name}. The board file equals E1 byte for byte.')
