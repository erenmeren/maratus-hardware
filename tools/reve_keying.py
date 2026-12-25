"""Can the Core or the contact board go on turned by 180 degrees? Solids from the Dock's CAD, positions from the saved board."""
import json
from pathlib import Path
import subprocess

from build123d import Axis, Circle, Pos, extrude
import dock_print as dock
import enclosure


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def check():
    raw = subprocess.check_output(['python3', Path(__file__).with_name('reve_checks.py'), '--contacts'])
    pcb = json.loads(raw)
    front, d, models, _ = dock.tile()
    body = front.core()['core-body']
    pins = [Pos(x, y, 0) for x, y in front_pins(front, pcb)]
    require(len(pins) == 24, len(pins))
    solid = sum((front.place(p * extrude(Circle(.45), amount=(dock.PIN_L - dock.SKIN))) for p in pins[1:]),
                front.place(pins[0] * extrude(Circle(.45), amount=(dock.PIN_L - dock.SKIN))))
    # turned, every pin (0.636 mm2) has to meet at least 1 mm of the solid floor
    right = dock.overlap(body, solid)
    middle = front.place(Pos(0, dock.CORE_H / 2, 0) * extrude(Circle(.01), amount=1)).faces().sort_by(Axis.Z)[-1]
    axis = Axis(middle.center(), middle.normal_at())
    wrong = dock.overlap(body.rotate(axis, 180), solid)
    require(right < .001 and wrong > 24 * .636 * 1.0, (right, wrong))
    print(f'PASS 24 pins against the Core body: right way {right:.3f} mm3, turned by 180 degrees {wrong:.1f} mm3 (it cannot sit).')
    xs = [x for x, _ in pcb['holes'].values()]
    ys = [y for _, y in pcb['holes'].values()]
    px = [x for x, _ in pcb['pins'].values()]
    py = [y for _, y in pcb['pins'].values()]
    cx, cy = (min(px) + max(px)) / 2, (min(py) + max(py)) / 2
    turned = [min(((2*cx-x-a)**2 + (2*cy-y-b)**2)**.5 for a, b in zip(xs, ys)) for x, y in zip(xs, ys)]
    require(max(turned) > 1.5, turned)
    print(f'PASS contact board turned in its 24 holes: screw holes off by up to {max(turned):.2f} mm.')
    print('The base board is an L and fits one way. The cable has a polarised housing at both ends: check pin 1 to pin 1.')


def front_pins(front, pcb):
    """The header's pins in the Core face's u, v: columns along u, a row 2.54 mm above the other."""
    px = [x for x, _ in pcb['pins'].values()]
    py = [y for _, y in pcb['pins'].values()]
    cx, cy = (min(px) + max(px)) / 2, (min(py) + max(py)) / 2
    return [(x - cx, dock.CV - (y - cy)) for x, y in pcb['pins'].values()]


if __name__ == '__main__':
    check()
