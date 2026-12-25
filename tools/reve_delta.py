"""Compare the three boards of E5 with E4 in the local Git history: parts, pad nets, copper."""
from collections import Counter
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from reve_checks import ROOT, board, k, require

BASE = '507098d'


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


def parent(name):
    return subprocess.check_output(['git', 'show', f'{BASE}:hardware/{name}/maratus-{name}.kicad_pcb'], cwd=ROOT)


def compare(name):
    with TemporaryDirectory() as path:
        before = Path(path) / f'maratus-{name}.kicad_pcb'
        before.write_bytes(parent(name))
        old, new = k.LoadBoard(str(before)), board(name)
    a, b = footprints(old), footprints(new)
    gone, added = sorted(a.keys() - b.keys()), sorted(b.keys() - a.keys())
    kept = a.keys() & b.keys()
    value = sorted(r for r in kept if a[r][:2] != b[r][:2])
    moved = sorted(r for r in kept if a[r][:2] == b[r][:2] and a[r] != b[r])
    pins = lambda q: Counter({p: n for p, n in pinmap(q).items() if p[0] in kept and p[0] not in value})
    rewired = sorted({f'{p[0]}.{p[1]}' for p in (pins(old) - pins(new)) + (pins(new) - pins(old))})
    out, drawn = tracks(old) - tracks(new), tracks(new) - tracks(old)
    print(f'== {name}: {len(a)} footprints in E4, {len(b)} in E5')
    for label, items in (('removed', gone), ('added', added), ('another value or footprint', value), ('moved or turned', moved),
                         ('pads on another net', rewired), ('nets with changed copper', sorted({q[0] for q in out + drawn}))):
        print(f'  {label} ({len(items)}):', *(items or ['none']))
    print('  tracks and vias removed', out.total(), 'and new', drawn.total())
    return gone, added, value, moved


if __name__ == '__main__':
    print('Core E4 and Dock E, commit', BASE, 'compared with the saved PCB files. Zone fills and graphics excluded.')
    for name in ('core', 'dock-base', 'dock-contact'):
        compare(name)
