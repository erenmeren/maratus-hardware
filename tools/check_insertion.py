#!/usr/bin/env python3
"""The Core's board goes into its one-piece body with the USB-C shell in the wall: a path, tried in small steps (build123d).

  out/tools/cadenv/bin/python tools/check_insertion.py

The board model with the 20 rear targets is moved out of the body along PATH: tilt about the USB-C mouth (degrees, top edge
up), shift towards the bottom wall and lift (mm). At every step the volume it shares with the body has to be 0.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from build123d import Axis, Compound, Pos, import_step

import enclosure as e
import mech as m

PATH = [(0, 0, 0), (2.0, 0.05, 0), (4.0, 0.03, 0), (5.5, -0.03, 0), (6.5, -0.1, 0), (7.25, -0.25, 0), (7.5, -0.6, 0),
        (7.5, -1.0, 0), (7.75, -1.45, 0), (7.75, -1.45, 14)]
STEP = (0.25, 0.05, 0.5)                          # degrees, mm along the wall's normal, mm of lift
S = {}


def load():
    e.PLACEHOLDERS = e.ROOT / "out/revd/mechanical/boxes.json"      # written by revd_mechanics.py from the placement file
    board = Pos(0, 0, -m.PCB_T) * import_step(str(e.BASE / "maratus-core-pcb.step"))
    # Parts on the front, 4 mm or more inside the board's edge, cannot reach the body before the board itself does.
    inner = lambda b: b.min.Z > -0.05 and b.min.X > 4 and b.max.X < m.PCB_W - 4 and b.max.Y < -4 and b.min.Y > 4 - m.PCB_H
    solids = [s for s in board.solids() if not inner(s.bounding_box())]
    S["moving"] = Compound(children=[*solids, *e.placeholders().values(), *e.dummies()["targets-dummy"].solids()])
    # the body in tiles: a part is then cut only with what lies near it
    body, xs, ys = e.body(), (-7, 13, 23, 30, 44, 51, 61, 81), (-17, 15, 56, 66, 72.2, 75)
    tiles = [body & e.block(x0, y0, x1, y1, -6, 8) for x0, x1 in zip(xs, xs[1:]) for y0, y1 in zip(ys, ys[1:])]
    S["body"] = Compound(children=[s for t in tiles if t for s in t.solids()])


def shared(pose):
    a, dy, dz = pose
    axis = Axis((0, -m.USB_MOUTH, e.USB_Z), (1, 0, 0))
    return e.overlap(S["body"], Pos(0, -dy, dz) * S["moving"].rotate(axis, a))


def poses():
    out = [PATH[0]]
    for p, q in zip(PATH, PATH[1:]):
        n = max(1, *(int(abs(b - a) / s + 0.999) for a, b, s in zip(p, q, STEP)))
        out += [tuple(a + (b - a) * i / n for a, b in zip(p, q)) for i in range(1, n + 1)]
    return out


def main():
    todo = poses()
    with ProcessPoolExecutor(6, mp_context=get_context("spawn"), initializer=load) as pool:
        found = list(pool.map(shared, todo))
    for pose, v in zip(todo, found):
        if v > 0.001:
            print("  overlap %.3f mm3 at tilt %.2f, shift %.2f, lift %.2f" % (v, *pose))
    worst = max(found)
    print(f"{'PASS' if worst <= 0.001 else 'FAIL'} {len(todo)} positions, largest overlap {worst:.3f} mm3. "
          "Not covered: print tolerance, the antenna cable, the hand.")
    return worst > 0.001


if __name__ == "__main__":
    sys.exit(main())
