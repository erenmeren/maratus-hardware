"""Optional comparison to the parent design, requires Rev D in the local Git history."""
from collections import Counter
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from reve_checks import ROOT, board, k, require

BASE = '7500ecf5ae6473e3a95cf725b1423de4d29b307a'


def footprints(b):
    return {f.GetReference(): (f.GetValue(), f.GetFPIDAsString(), f.GetOrientationDegrees(),
                               tuple(f.GetPosition()), f.IsFlipped(), f.IsDNP())
            for f in b.GetFootprints()}


def pinmap(b):
    return Counter((f.GetReference(), p.GetNumber(), p.GetNetname())
                   for f in b.GetFootprints() for p in f.Pads())


def tracks(b):
    return Counter((t.GetNetname(), b.GetLayerName(t.GetLayer()), tuple(t.GetStart()), tuple(t.GetEnd()),
                    t.GetWidth(k.F_Cu) if isinstance(t, k.PCB_VIA) else t.GetWidth(),
                    t.GetDrillValue() if isinstance(t, k.PCB_VIA) else 0) for t in b.GetTracks())


def compare(name, allowed_fps, allowed_nets):
    with TemporaryDirectory() as path:
        before = Path(path) / f'maratus-{name}.kicad_pcb'
        before.write_bytes(subprocess.check_output(['git', 'show', f'{BASE}:hardware/{name}/{before.name}'], cwd=ROOT))
        old = k.LoadBoard(str(before))
        new = board(name)
        a, b = footprints(old), footprints(new)
        delta = {r for r in a.keys() | b.keys() if a.get(r) != b.get(r)}
        require(delta == allowed_fps, (name, delta))
        removed, added = pinmap(old) - pinmap(new), pinmap(new) - pinmap(old)
        expected = Counter([('TP501','1','PHY_3V3'), ('TP502','1','GND')]) if name=='core' else Counter()
        require(not removed and added == expected, (name, removed, added))
        ta, tb = tracks(old), tracks(new)
        nets = {item[0] for item in (ta-tb)+(tb-ta)}
        require(nets == allowed_nets, (name, nets))
        if name == 'core':
            require(not (ta-tb) and (tb-ta).total() == 2, 'unexpected Core routing change')
        print(f'PASS {name}. Old pad nets unchanged. Changed or new footprints', *sorted(delta))
        print('  Changed track/via nets', sorted(nets), 'removed', (ta-tb).total(), 'added', (tb-ta).total())


if __name__ == '__main__':
    print('Rev D baseline', BASE, 'compared with saved PCB files. Zone fills and graphics excluded.')
    compare('core', {'TP501','TP502','R709','L401'}, {'GND','PHY_3V3'})
    compare('dock-base', {'R103'}, {'GND','/dock-base/CHASSIS','/dock-base/ETH_TX_P','/dock-base/ETH_TX_N'})
    compare('dock-contact', {'H1'}, set())
