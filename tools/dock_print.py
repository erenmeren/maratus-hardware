#!/usr/bin/env python3
"""Maratus Dock, print prototypes for the Core as it stands: the Startek panel in the lens body (13.29 mm
thick), 20 single gold targets on the back (2 x 10 at 3.0 mm, rows 3.0 mm apart, centre (37.0, 61.5) of the board), two
magnets 10.5 mm above the field and 23.5 mm either side, the M4 lock nut 11 mm above it (tools/mech.py). One look,
D TILE (owner, 2026-12-13): the Core lies on a wedge of its own outline, 25 degrees from the table.

  out/tools/cadenv/bin/python tools/dock_print.py  -> mechanical/dock-lens-tile/

Made to print and to try the look and the fit with a printed Core. Inside the Dock:
- The contacts: 14 BAT WIRELESS BWCD-L5.0W2.0H2.5 spring pins (LCSC C2826549;
  docs/reference/batwireless_BWCD-L5.0W2.0H2.5.pdf p.5: 5.0 mm free, flange 2.00 mm and 0.50 high, barrel 1.50 mm to
  3.50 mm over its seat, plunger 0.90 mm; 75 +/- 20 g at its working height, which the sheet does not give, nor the
  stroke) soldered on a contact board 38 x 9 x 1.2 mm, opposite the Core's targets.
  Board and pins sit in a printed contact cartridge (`contacts`): a 1.5 mm plate
  with a 1.7 mm hole per pin that holds its barrel upright, and two pillars behind it, onto which the board is
  screwed on the bench (two M2 x 4 self-tapping screws from its back; 14 pins nominally exert about 10.3 N). The
  cartridge lies in a pocket of the Dock's face, its face 0.1 mm under the Dock's, held by two countersunk M2 x 6
  from the front, so the board needs no way in from behind. The tips stand 1.0 mm out of the
  Dock's face, so a target 0.10 mm behind the Core's rear face presses each pin 0.9 mm: the geometry of
  tools/contact_test_print.py's BW block. If its test shows another press, change TIP and print the cartridge again.
  The cable soldered on the back and its bend are not modelled. Check the 2.4 mm gap on a sample.
- A printed peg on the face goes into the Core's lock hole (4.3 mm for 0.75 mm in its 4.5 mm hole, then a 3.0 mm
  nose 1.3 mm into the M4 nut's bore, under its 3.24 mm minor diameter) and puts the Core in place; the magnets pull
  it on. There is no lock bolt.
- Two pockets, each for a stack of two 10 x 2 mm discs, opposite the Core's two magnets, closed at the front by
  0.5 mm of plastic and open to the inside (owner, 2026-11-21: the magnets stay inside, as in the Core).
- The port drawer of tools/dock.py (port panel, shelf, base board with RJ45 and USB-C), unchanged.
Not a tooling design; not printed, not tried. The magnets' pull is calculated, not measured; the pins' stroke is not
known (the contact test finds it).
"""
import json
import math
import pathlib
import sys

from build123d import Circle, Compound, Cone, Pos, RectangleRounded, Rot, export_step, export_stl, extrude, import_step

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import dock  # noqa: E402
import enclosure as core  # noqa: E402
import mech as m  # noqa: E402
from dock import BIG, Drawer, above, block, box, magnets  # noqa: E402

BODY = "lens"                                        # the only Core body
ROOT = pathlib.Path(__file__).resolve().parent.parent / "mechanical"
CORE_W, CORE_H = core.OX1 - core.OX0, core.OY1 - core.OY0
CORE_D = core.Z_TOP - core.Z_REAR                    # rear face to the front face (lens or glass)
CV = core.OY1 - m.REAR_PADS[1]                       # v of the pad field's centre (its u is 0)
V_LOCK = core.OY1 - m.DOCK_LOCK[0][1]                # v of the Core's M4 nut
MAG_UV = [(x - m.PCB_W / 2, core.OY1 - y) for x, y in m.DOCK_MAGNETS]
MAG_SKIN = core.MAGNET_SKIN                         # plastic in front of the Dock's magnets, as in the Core
# Guide only populated springs. The other six Core targets must face solid plastic.
TARGETS = [(x - m.PCB_W / 2, core.OY1 - y) for x, y in m.TARGETS]
FIELD = [(u, v) for u, v in TARGETS
         if round((13.5 - u) / 3) + 1 not in ({8, 9} if v > CV else {5, 6, 7, 9})]
# BWCD-L5.0W2.0H2.5 (p.5): free length, flange diameter and height, barrel diameter and its top over the seat, plunger
PIN_FREE, PIN_FLANGE, PIN_FLANGE_H, PIN_BARREL, PIN_BARREL_H, PIN_PLUNGER = 5.0, 2.0, 0.5, 1.5, 3.5, 0.9
TIP = 1.0                                            # tips in front of the face: pressed TIP - TARGET_RECESS = 0.9 mm
SEAT = TIP - PIN_FREE                                # the board's front face behind the Core's rear face: -4.0
GUIDE_T, GUIDE_HOLE = 1.5, 1.7                       # the cartridge's plate over the field, a hole per pin
CART_FACE = -0.1                                     # the cartridge's face under the Dock's face
CART_MAIN, CART_EARS = (39.0, 11.0, 2.0), (49.0, 5.5, 2.7)   # its outline, two rounded rectangles: width, height, r
EAR_V = CV + 1.15                                   # eccentric flange and matching recess key the whole cartridge
CART_SCREWS = (-22.0, 22.0)                          # u of the two countersunk M2 x 6 in its ears
BOARD = (38.0, 9.0, 1.2)                             # contact board: width, height, thickness
BOARD_SCREWS = ((-17.25, CV + 0.90), (17.0, CV))    # H1 at 1.75, 3.60 and H2 at 36, 4.50 on the PCB
PILLAR = 4.0                                         # their pillars on the cartridge's back
PEG = (4.3, 0.75, 3.0, 1.3, 0.3)                     # lock-hole peg: diameter and length, nose diameter and length, chamfer
# Recess for a self-adhesive bumper under the Dock (owner, 2026-11-21: they must not slide; little height): 3M Bumpon
# SJ5302, clear, 7.9 mm across and 2.2 mm high, so 1.0 mm stands out of a 1.2 mm deep recess.
FOOT = (8.4, 1.2)
PILOT = (0.85, 7.0)                                  # pilot hole of an M2 screw into a pillar: radius, depth


def inside(part, probe):
    return (probe - part).volume < 0.01


def check_pilots(hull, places, z0):
    """Each M2 pilot hole, with 0.6 mm of plastic round it, has to stay inside the Dock's outer shape, which is
    rounded at its front corners."""
    for x, y in places:
        probe = Pos(x, y, z0) * extrude(Circle(PILOT[0] + 0.6), amount=PILOT[1])
        assert inside(hull, probe), f"the pilot hole at ({x:.1f}, {y:.1f}) breaks out of the Dock"


def feet(part, places):
    """Bumper recesses cut into `part` from below, each checked for 1 mm of plastic round it and 0.8 mm above it."""
    d, h = FOOT
    for x, y in places:
        probe = Pos(x, y, 0) * extrude(Circle(d / 2 + 1.0), amount=h + 0.8)
        assert inside(part, probe), f"the bumper recess at ({x:.1f}, {y:.1f}) is too near an edge or another hole"
        part -= Pos(x, y, -0.01) * extrude(Circle(d / 2), amount=h + 0.01)
    return part


class Frame:
    """Core-local (u right, v up from the bottom edge, w from the rear face to the front) -> Dock (x right, y back,
    z up, table at z = 0); the Core leans back `lean` degrees from upright, its bottom rear edge at (y0, z0)."""

    def __init__(self, lean, y0, z0):
        self.lean, self.y0, self.z0 = lean, y0, z0
        self.sin, self.cos = math.sin(math.radians(lean)), math.cos(math.radians(lean))

    def place(self, part):
        return Pos(0, self.y0, self.z0) * Rot(90 - self.lean, 0, 0) * part

    def pt(self, v, w):
        return self.y0 + v * self.sin - w * self.cos, self.z0 + v * self.cos + w * self.sin

    def core(self):
        to_local = Pos(-m.PCB_W / 2, core.OY1, -core.Z_REAR)
        parts = core.dummies()
        out = {"core-body": core.body(), "core-panel": parts["panel-dummy"], "core-magnets": core.magnets()}
        if "lens-dummy" in parts:
            out["core-lens"] = parts["lens-dummy"]
        return {k: self.place(to_local * p) for k, p in out.items()}

    def screen(self):
        ax, ay, aw, ah = m.PANEL_AA
        u0, v1 = m.PANEL_X0 + ax - m.PCB_W / 2, core.OY1 - (core.PY0 + ay)
        return [(u, *self.pt(v, CORE_D + 0.03)) for u, v in ((u0, v1 - ah), (u0 + aw, v1 - ah), (u0 + aw, v1), (u0, v1))]


def peg():
    """The lock-hole peg in the Core-local frame, standing on the face (w = 0): diameter, then the chamfered nose."""
    d, length, nd, nl, ch = PEG
    part = Pos(0, V_LOCK, -0.5) * extrude(Circle(d / 2), amount=length + 0.5)
    part += Pos(0, V_LOCK, length) * extrude(Circle(nd / 2), amount=nl - ch)
    return part + Pos(0, V_LOCK, length + nl - ch / 2) * Cone(nd / 2, nd / 2 - ch, ch)


def outline(grow, w0, w1):
    """The cartridge's outline grown by `grow`, from w0 to w1 (Core-local)."""
    (mw, mh, mr), (ew, eh, er) = CART_MAIN, CART_EARS
    return (Pos(0, CV, w0) * extrude(RectangleRounded(mw + 2 * grow, mh + 2 * grow, mr + grow), amount=w1 - w0)
            + Pos(0, EAR_V, w0) * extrude(RectangleRounded(ew + 2 * grow, eh + 2 * grow, er + grow), amount=w1 - w0))


def cartridge():
    """The contact cartridge (Core-local, as it lies in the Dock): plate with the guide holes, pillars for the board,
    countersunk holes for the two screws into the Dock. Print it face down."""
    back = CART_FACE - GUIDE_T
    part = outline(0, back, CART_FACE)
    for u, v in BOARD_SCREWS:
        part += Pos(u, v, SEAT) * extrude(Circle(PILLAR / 2), amount=back - SEAT)
        part -= Pos(u, v, SEAT - 0.01) * extrude(Circle(0.85), amount=3.0)     # pilot hole, 3 mm from the board
    for u, v in FIELD:
        part -= Pos(u, v, back - 0.01) * extrude(Circle(GUIDE_HOLE / 2), amount=GUIDE_T + 0.02)
    for u in CART_SCREWS:
        part -= Pos(u, EAR_V, back - 0.01) * extrude(Circle(1.2), amount=GUIDE_T + 0.02)
        part -= Pos(u, EAR_V, CART_FACE - 0.4) * Cone(1.2, 2.0, 0.8)                # 90 degree head, 4.0 mm, flush
    return part


def front(f, hull):
    """What the Dock has where it meets the Core: (solid to add inside `hull`, solid to add on the face, cutter)."""
    back = CART_FACE - GUIDE_T
    add = magnets(f, MAG_UV, MAG_SKIN)[0] & hull
    add += f.place(outline(3.0, back - 2.0, 0)) & hull                # floor round the cartridge's pocket
    for u in CART_SCREWS:                                               # bosses for its two screws
        add += f.place(Pos(u, EAR_V, back - 5.0) * extrude(Circle(3.0), amount=5.0 - back)) & hull
    bw, bh, bt = BOARD
    cut = f.place(outline(0.2, back, 1.0))                              # the cartridge's pocket
    cut += f.place(box(-bw / 2 - 0.6, CV - bh / 2 - 0.2, SEAT - bt - 2.4, bw / 2 + 0.4, CV + bh / 2 + 0.2, back + 0.01))
    for u in CART_SCREWS:                                               # pilot holes, 5 mm deep
        cut += f.place(Pos(u, EAR_V, back - 5.0) * extrude(Circle(0.85), amount=5.01))
    cut += magnets(f, MAG_UV, MAG_SKIN)[1]
    face = f.place(peg())
    return add, face, cut


def contact_part(f):
    """The contact board and its 14 pins, pressed as when the Core is on the Dock (tips on the targets, 0.10 mm
    behind the Core's rear face), for the overlap check."""
    bw, bh, bt = BOARD
    part = box(-bw / 2, CV - bh / 2, SEAT - bt, bw / 2, CV + bh / 2, SEAT)
    for u, v in BOARD_SCREWS:
        part -= Pos(u, v, SEAT - bt - .01) * extrude(Circle(1.1), amount=bt + .02)
    # Envelope for R101 and solder on the back at KiCad (20.25, 6.35).
    part += box(.50, CV - 2.25, SEAT - bt - .55, 2., CV - 1.45, SEAT - bt)
    for u, v in FIELD:
        part += Pos(u, v, SEAT) * extrude(Circle(PIN_FLANGE / 2), amount=PIN_FLANGE_H)
        part += Pos(u, v, SEAT) * extrude(Circle(PIN_BARREL / 2), amount=PIN_BARREL_H)
        part += Pos(u, v, SEAT) * extrude(Circle(PIN_PLUNGER / 2), amount=m.TARGET_RECESS - SEAT)
    return f.place(part)


def base_board(d):
    """The base board from KiCad with clearance envelopes for J2, J3 and the three leadless ICs."""
    src = ROOT / "dock" / "maratus-dock-base-pcb.step"
    solids = [Pos(*d.xy(0, 0), d.top - dock.BASE["t"]) * Rot(0, 0, 180) * import_step(str(src))]
    for (x0, y0, x1, y1), h in ((dock.BASE["jack"][:4], dock.BASE["jack"][4]), (dock.BASE["j3"], dock.PLUG_THT),
                             ((6.51, 7.43, 8.21, 9.13), .50), ((6.16, 11.52, 8.26, 13.12), .70),
                             ((12.17,20.15,14.27,22.25), .80)):
        (ax, ay), (bx, by) = d.xy(x0, y0), d.xy(x1, y1)
        solids.append(block(bx, ay, d.top, ax, by, d.top + h))
    return Compound(children=solids)


def tile():
    """D: the Core lies on a wedge of its own outline, its glass 25 degrees from the table, its bottom edge in front.
    The wedge is a 2.2 mm shell on an orange 3 mm base plate (four countersunk M2 screws from below); its rear wall
    is upright and carries the port panel. A peg on the face goes into the Core's lock hole and puts
    the Core in place; no lock bolt."""
    # thick 13: the shape the owner printed; the spring pins and their board reach 7.6 mm behind the face
    tilt, thick, plate_t, wall, rear = 25.0, 13.0, 3.0, 2.2, 5.0
    f = Frame(90 - tilt, CORE_D * math.sin(math.radians(tilt)), thick * math.cos(math.radians(tilt)))
    y_rear = f.pt(CORE_H, 0)[0]
    outline = lambda grow, w0, w1: f.place(Pos(0, CORE_H / 2, w0) * extrude(
        RectangleRounded(CORE_W + 2 * grow, CORE_H + 2 * grow, core.R_OUT + grow), amount=w1 - w0))
    upto = lambda y: block(-BIG, y - BIG, -BIG, BIG, y, BIG)
    solid = outline(0, -120, 0) & upto(y_rear) & above(0)
    plate, hull = solid & block(-BIG, -BIG, 0, BIG, BIG, plate_t), solid & above(plate_t)
    cav = outline(-wall, -120, -wall) & upto(y_rear - rear) & above(plate_t - 1)
    shell = hull - cav
    add, face, cutter = front(f, hull)
    shell += add
    d = Drawer(y_rear - 1.0, plate_t)                    # the panel 1 mm inside the rear face
    # The front pillars at y = 20, where their pilot holes stay clear of the rounded front corners (check_pilots).
    pillars = [(sgn * (CORE_W / 2 - wall - 2.0), y, 4.0, 6.0) for sgn in (-1, 1) for y in (20.0, y_rear - rear - 8.0)]
    check_pilots(hull, [(x, y) for x, y, _, _ in pillars], plate_t)
    for x, y, px, py in pillars:
        shell += block(x - px / 2, y - py / 2, plate_t, x + px / 2, y + py / 2, plate_t + 8) & hull
        shell -= Pos(x, y, plate_t) * extrude(Circle(0.85), amount=7)
        plate -= Pos(x, y, 0) * extrude(Circle(1.15), amount=plate_t) + Pos(x, y, 0.6) * Cone(1.95, 0.75, 1.2)
    shell -= cutter
    shell += face
    shell -= d.opening(rear + 1, 0.2)
    for i in range(len(dock.DRAWER_SCREWS)):
        plate -= d.screw(i, plate_t)
    y_front = plate.bounding_box().min.Y
    plate = feet(plate, [(sgn * (CORE_W / 2 - 12.0), y) for sgn in (-1, 1) for y in (y_front + 8.0, y_rear - 7.0)])
    printed = {"shell": (shell, "body"), "plate": (plate, "accent")}
    note = (f"wedge {CORE_W:.1f} wide, {y_rear:.1f} deep, rear wall {f.pt(CORE_H, 0)[1]:.1f} mm high; glass "
            f"{tilt:.0f} degrees from the table; base plate {plate_t:.0f} mm")
    return f, d, printed, note


VARIANTS = {"tile": tile}


def overlap(a, b):
    return sum(h.volume for h in (s & t for s in a.solids() for t in b.solids()) if h)


def build(name):
    out = ROOT / f"dock-{BODY}-{name}"
    out.mkdir(parents=True, exist_ok=True)
    f, d, printed, note = VARIANTS[name]()
    printed["contacts"] = (f.place(cartridge()), "body")
    parts = {**{k: p for k, (p, _) in printed.items()}, "drawer": d.part(), **f.core(),
             "dock-magnets": magnets(f, MAG_UV, MAG_SKIN)[2], "base-board": base_board(d),
             "dock-contact": contact_part(f)}
    for key in [*printed, "drawer"]:
        part = parts[key]
        assert part.is_valid and len(part.solids()) == 1, f"{key}: {len(part.solids())} solids"
        bb = part.bounding_box()
        print(f"{BODY} {name} {key}: {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm, {part.volume / 1000:.1f} cm3")
        export_step(part, str(out / f"maratus-dock-{BODY}-{name}-{key}.step"))
    for key, part in parts.items():
        export_stl(part, str(out / f"{key}.stl"), tolerance=0.03, angular_tolerance=0.2)
    # the cartridge once more as it is printed: face down on the bed
    export_stl(Rot(180, 0, 0) * Pos(0, -CV, -CART_FACE) * cartridge(), str(out / "contacts-print.stl"),
               tolerance=0.01, angular_tolerance=0.1)
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if {a, b} <= {"core-body", "core-panel", "core-lens", "core-magnets"}:
                continue
            v = overlap(parts[a], parts[b])
            assert v < 0.05, f"{BODY} {name}: {a} collides with {b} ({v:.2f} mm3)"
    print(f"  no overlap between any two of: {', '.join(names)}")
    allbb = Compound(children=list(parts.values())).bounding_box()
    print(f"  docked: {allbb.size.X:.1f} wide, {allbb.size.Y:.1f} deep, {allbb.max.Z:.1f} mm high; {note}")
    export_step(Compound(children=list(parts.values())), str(out / f"maratus-dock-{BODY}-{name}-assembly.step"))
    mats = {**{k: mat for k, (_, mat) in printed.items()}, "drawer": "body", "core-body": "body", "core-panel": "glass",
            "core-magnets": "steel", "dock-magnets": "steel", "base-board": "dark", "dock-contact": "dark"}
    if "core-lens" in parts:
        mats["core-lens"] = "glass"
    scene = {"parts": mats, "screen": f.screen(),
             "size": [round(allbb.size.X, 1), round(allbb.max.Y, 1), round(allbb.max.Z, 1)]}
    (out / "scene.json").write_text(json.dumps(scene, indent=1))


if __name__ == "__main__":
    for variant in [a for a in sys.argv[1:] if a in VARIANTS] or VARIANTS:
        build(variant)
