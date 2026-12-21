"""Use KiCad mounting centres and the real CAD solids to test both 180 degree mistakes."""
from math import dist, pi
import json
from pathlib import Path
import subprocess

from build123d import Axis, Circle, GeomType, Pos, extrude
import dock_print as dock


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def check():
    raw = subprocess.check_output(['python3', Path(__file__).with_name('reve_checks.py'), '--contacts'])
    pcb = json.loads(raw)
    axis = Axis((0, dock.CV, 0), (0, 0, 1))
    cart = dock.cartridge()
    front, _, models, _ = dock.tile()
    shell = models['shell'][0]
    guides = [f for f in cart.faces() if f.geom_type == GeomType.CYLINDER and
              abs(f.radius - .85) < 1e-4 and abs(f.area - pi * 1.7 * 1.5) < 1e-4]
    require(len(guides) == 14, ('guides', len(guides)))
    blocked = []
    for ref, (x, y, populated) in sorted(pcb['pins'].items()):
        u, v = x - 19, dock.CV + 4.5 - y
        barrel = Pos(u, v, dock.SEAT) * extrude(Circle(.75), amount=3.5)
        volume = dock.overlap(cart, barrel)
        require(volume < 1e-6 if populated else volume > 1.8, (ref, populated, volume))
        if populated and dock.overlap(cart, barrel.rotate(axis, 180)) > 1.8:
            blocked.append(ref)
    require(len(blocked) == 6, blocked)
    print('PASS 14 fitted barrels enter, six DNP locations closed. Blocked when reversed:', *blocked)
    offsets = []
    for ref, (x, y) in sorted(pcb['holes'].items()):
        u, v = x - 19, dock.CV + 4.5 - y
        pilot = Pos(u, v, dock.SEAT) * extrude(Circle(.849), amount=2.95)
        require(dock.overlap(cart, pilot) < 1e-6, ref)
        require(min(dist((u,v), p) for p in dock.BOARD_SCREWS) < 1e-6, ref)
        # Nominal Ø4 x 1.6 mm external head envelope behind the PCB.
        head = Pos(u, v, dock.SEAT - 1.2 - 1.6) * extrude(Circle(2.), amount=1.6)
        require(dock.overlap(shell, front.place(head)) < 1e-6, (ref, 'screw head'))
        offsets.append(min(dist((-u, 2*dock.CV-v), p) for p in dock.BOARD_SCREWS))
    require(min(offsets) > .8, offsets)
    print(f'PASS M2 pilots aligned and 4 x 1.6 mm head envelopes clear. Minimum reversed centre offset {min(offsets):.3f} mm.')
    correct = dock.overlap(front.place(cart), shell)
    reversed_volume = dock.overlap(front.place(cart.rotate(axis, 180)), shell)
    require(correct < .001 and reversed_volume > 5, (correct, reversed_volume))
    print(f'PASS shell vs cartridge interference 0° {correct:.3f} mm³, 180° {reversed_volume:.3f} mm³.')
    for u in dock.CART_SCREWS:
        pilot = Pos(u, dock.EAR_V, dock.CART_FACE-dock.GUIDE_T-4.9) * extrude(Circle(.849), amount=6.4)
        require(dock.overlap(cart, pilot) < 1e-6 and dock.overlap(shell, front.place(pilot)) < 1e-6, u)
    print('PASS ear pilot paths. Nominal geometry only. Check guides, stroke, fastening and harness on a sample.')


if __name__ == '__main__':
    check()
