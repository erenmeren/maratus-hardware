#!/usr/bin/env python3
"""List production process exceptions explicitly, independent of design rule clearance checks."""
from collections import Counter
from pathlib import Path
import pcbnew as k

ROOT = Path(__file__).resolve().parents[1]


def examine(board):
    path = ROOT/f'hardware/{board}/maratus-{board}.kicad_pcb'
    b = k.LoadBoard(str(path))
    lands = [p for p in b.GetPads() if p.GetAttribute()==k.PAD_ATTRIB_SMD and p.GetNumber()
             and (p.IsOnLayer(k.F_Cu) or p.IsOnLayer(k.B_Cu))]
    small = Counter()
    for p in lands:
        # For a chamfered custom pad GetSize only describes the primitive anchor.
        box = p.GetBoundingBox()
        w,h = sorted(tuple(box.GetSize()))
        if w < 250000:
            small[p.GetParentFootprint().GetReference(),w,h] += 1
    vias = [v for v in b.GetTracks() if isinstance(v,k.PCB_VIA)]
    print(board, 'nominal via lands, drill and count in mm')
    for (outer,drill),count in sorted(Counter((v.GetWidth(k.F_Cu),v.GetDrill()) for v in vias).items()):
        if outer-drill < 150000 or drill < 150000:
            raise ValueError((board,outer,drill))
        print(f'  {outer/1e6:.3f}/{drill/1e6:.3f}  {count}')
    inside = [v for v in vias if any(p.HitTest(v.GetPosition()) for p in lands)]
    print('  via centres in numbered copper SMD lands',len(inside))
    # The Dock is ordered without filled vias: solder would run into an open hole.
    if board != 'core' and any(p.HitTest(v.GetPosition(),v.GetDrill()//2) for v in vias for p in lands):
        raise ValueError((board,'hole in a solder land'))
    # No fabrication acceptance inferred from track DRC. Narrow IC terminals are package-specific.
    for (ref,w,h),count in sorted(small.items()):
        print(f'  REVIEW {ref}  {count} x {w/1e6:.4f} by {h/1e6:.4f} mm')
    print(f'  {sum(small.values())} lands with a dimension under 0.25 mm, {len(set(key[0] for key in small))} footprints')


if __name__=='__main__':
    print('JLCPCB published general capabilities and filled/capped via guide. Review package-specific lands with CAM.')
    print('Via-centre count excludes partial overlaps. The Core needs resin filling, planarization and copper capping.')
    for name in ('core','dock-base','dock-contact'):
        examine(name)
