#!/usr/bin/env python3
"""Maratus Dock, print prototypes for the Core E5 (tools/mech.py, tools/enclosure.py). One look, D TILE (owner,
2026-12-13): the Core lies on a wedge of its own outline, 25 degrees from the table.

  out/tools/cadenv/bin/python tools/dock_print.py  -> mechanical/dock-lens-tile/

Made to print and to try the look and the fit with a printed Core. Inside the Dock:
- The contacts: a standard 2 x 12 pin header at 2.54 mm (XFCN PZ254V-12-24P, LCSC C492429,
  docs/reference/xfcn_pz254v-12-24p.pdf: pins 0.64 mm square, 6.0 mm over an insulator 5.0 mm wide and 2.5 mm high, tails
  3.0 mm, 3 A) on the contact board. The insulator lies behind a 1.0 mm skin of the Dock's face, the pins go through it and
  stand 5.0 mm out: 4.4 mm into the Core's socket, 0.6 mm short of the Core's board. The board is screwed to the inside of
  the face with four M2 x 4; a ready-made 10-way JST PH cable goes from its back to the base board. A Core turned by half a
  turn meets the pins with its solid rear face.
- The lock (owner, 2026-12-24): an M4 x 10 socket head screw (ISO 4762) from the inside into the Core's brass insert.
- Four pockets, each for a stack of two 10 x 2 mm discs, opposite the Core's magnets, closed at the front by 0.5 mm.
- A round hole over the Core's user key (owner, 2026-12-24): with the base plate off, a finger presses the key; the lock
  stays closed.
- The light line (owner, 2026-12-24: in the Dock, not in the Core): an LED strip 2.7 mm wide stands in a channel in the
  shell's upper edge and shines into a ring of clear plastic. The ring drops in from above and is the Dock's upper rim.
  Aluminium tape (0.1 mm, 25 mm wide) lines the channel's inner wall behind the strip and goes through six slots in the floor
  into the Dock: it carries the LEDs' heat inside (tools/revd_light.py).
  Its lip rises LIP_H into the round of the Core's rear edge, so no gap shows between the two, and the Core holds it down.
- The base board hangs under four pillars of the shell, held by four M2 screws from below; nothing lies between it and the plate.
- USB-C is inside, LAN outside (owner, 2026-12-24): everybody needs the power cable and nobody but the installer is to take
  it out; the network is optional, its jack stands in the rear wall and has a plug. The USB-C cable leaves straight through a
  notch in the rear wall, open at the bottom: it is laid in, and the lock, one small part, is put over it. The lock stands
  between the plug's back and the inside of the rear wall, so a pull on the cable ends in the wall and not in the socket; its
  tongue closes the notch, and the plate keeps it in place. Its length follows the plug: there is a set. The rear wall
  leans: the foot is LEAN mm deeper than the top.
- The orange plate has no screws (owner, 2026-12-25): two hooks at the front, two spring arms at the sides near the rear. The
  arms lie in the plate's plane, so they bend along the printed layers. A finger nail or a coin in the slot at an arm's end
  pushes it inwards and frees that side.
Not a tooling design; not printed, not tried. The magnets' pull and the force it takes to plug 24 pins are not measured.
"""
import json
import math
import pathlib
import sys

from build123d import Axis, Box, Circle, Compound, Cone, Pos, RectangleRounded, Rot, export_step, export_stl, extrude, fillet, import_step

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import dock  # noqa: E402
import enclosure as core  # noqa: E402
import mech as m  # noqa: E402
from dock import BASE, BIG, SHELF_H, above, block, box, magnets  # noqa: E402

BODY = "lens"                                        # the only Core body
ROOT = pathlib.Path(__file__).resolve().parent.parent / "mechanical"
CORE_W, CORE_H = core.OX1 - core.OX0, core.OY1 - core.OY0
CORE_D = core.Z_TOP - core.Z_REAR                    # rear face to the front face (lens or glass)
CV = core.OY1 - m.REAR_PADS[1]                       # v of the pad field's centre (its u is 0)
V_LOCK = core.OY1 - m.DOCK_LOCK[0][1]                # v of the Core's M4 nut
MAG_UV = [(x - m.PCB_W / 2, core.OY1 - y) for x, y in m.DOCK_MAGNETS]
MAG_SKIN = core.MAGNET_SKIN                         # plastic in front of the Dock's magnets, as in the Core
TARGETS = [(x - m.PCB_W / 2, core.OY1 - y) for x, y in m.TARGETS]
# The pin header (xfcn_pz254v-12-24p.pdf): insulator length, width, height; pin's side, length over the insulator, tail
HEADER, PIN, PIN_L, PIN_TAIL = (30.48, 5.0, 2.5), 0.64, 6.0, 3.0
SKIN, PIN_HOLE = 1.0, 1.3                            # the face over the insulator; a hole per pin
SEAT = -SKIN - HEADER[2]                             # the contact board's front face: -3.5
BOARD_T = 1.6
BOARD_SCREWS = ((-18.5, CV), (18.5, CV), (-13.0, CV + 5.2), (16.05, CV + 5.2))
PLUG = (21.9, 4.5, CV + 2.6, 2.0)                    # B10B-PH-K-S on its back: width, depth, lower edge, middle (jst_ePH.pdf p.1)
LOCK_HEAD, LOCK_L, LOCK_SEAT = (7.0, 4.0), 10.0, -5.6  # ISO 4762 M4 x 10: head diameter and height; length; the head's seat
KEY_UV = (m.USER_KEY[0] - m.PCB_W / 2, core.OY1 - m.USER_KEY[1])
KEY_ACCESS = 16.0                                    # the finger hole's diameter
# The base board (hardware/dock-base, an L): Dock x = ORIGIN x - KiCad x, Dock y = ORIGIN y + KiCad y.
ORIGIN = (33.1, 38.0)
USB, JACK = (26.5, 58.0), (-3.81, 68.6, 94.0)       # x and mouth; middle, back and face
# The pillars it is screwed to: KiCad x, y of the M2 hole; the pillar's box (KiCad x0, y0, x1, y1), clear of the parts.
PILLARS = (((2.4, 2.4), (-0.8, -1.6, 5.4, 4.7)), ((13.2, 2.4), (10.2, -1.6, 16.2, 4.2)), ((18.0, 50.5), (15.0, 47.5, 21.0, 62.0)),
           ((43.3, 27.6), (40.3, 24.6, 47.0, 30.3)))
JACK_W, JACK_H, JACK_CUT = 16.1, 13.55, (16.7, 14.1)  # wurth_7499010121A.pdf p.1; its opening in the wall
LEAN, REAR_WALL = 12.0, 2.4
# Cables: height of the cable's middle, notch width, plug envelope (width, height, length), cable diameter.
# Lindy Anthra Line 36901/36902 (the maker's data): plug 12.7 x 7.3 x 30.8 mm, jacket 4.8 mm. Whether 30.8 mm counts the metal
# tip is not said: measure the plug from the socket's face to its back and take the lock of that length.
CABLES = {"usb": (1.63, 5.2, (12.7, 7.3, 30.8), 4.8)}
LOCK_W, LOCK_SET = 6.6, range(24, 32)                # the lock's half width; plug lengths of the set
# The plate's hooks: |x| from, to; the lip's reach. Its spring arms: y of root and tip, thickness, height; catch depth.
HOOK_X, HOOK_LIP, ARM_Y, ARM_T, ARM_H, CATCH = (24.0, 33.0), 3.0, (62.0, 86.0), 2.0, 8.0, 1.2
# Recess for a self-adhesive bumper under the Dock (owner, 2026-11-21: they must not slide; little height): 3M Bumpon
# SJ5302, clear, 7.9 mm across and 2.2 mm high, so 1.0 mm stands out of a 1.2 mm deep recess.
FOOT = (8.4, 1.2)
# The light line; depths from the Dock's outer face: the shell's wall outside the channel, the ring's blade, the LEDs' tops
# and the back of the strip's tape, the channel's inner face, the end of its inner wall. Strip: BTF-Lighting 0807SMD WS2812B,
# 5 V, 160 per metre, 2.7 mm wide (the shop's data); its thickness, 1.30 mm, is assumed.
L_WALL, L_BLADE, L_STRIP, L_IN, L_END = 0.9, (1.05, 2.25), (2.55, 3.85), 4.1, 5.4
L_REAR = 1.35                                        # the channel stays straight where the rear wall leans: this much deeper there
L_BAND, L_FLOOR, L_FLOOR_T, STRIP_W = -1.4, -6.8, 1.2, 2.7  # w: top of the outer wall, the channel's floor; strip's width
L_FOIL, FOIL_W, FOIL_AT = 1.0, 26.0, 17.0            # slots in the channel's floor for the aluminium tape: width, length, middle; two on the
#                                                      left, the right and the rear side. Between them and in front the floor holds the Core's seat
LIP_H, LIP_PLAY = 0.9, 0.15                          # the lip beside the Core's rear edge, which core.body() rounds by 2.5
L_WIRES = (34.0, 46.0)                               # v of the opening for the strip's ends and wires, right side, where the contact board's J2 is


def inside(part, probe):
    return (probe - part).volume < 0.01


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
        out = {"core-body": core.body(), "core-panel": parts["panel-dummy"], "core-magnets": core.magnets(),
               "core-key": parts["key"]}
        if "lens-dummy" in parts:
            out["core-lens"] = parts["lens-dummy"]
        return {k: self.place(to_local * p) for k, p in out.items()}

    def screen(self):
        ax, ay, aw, ah = m.PANEL_AA
        u0, v1 = m.PANEL_X0 + ax - m.PCB_W / 2, core.OY1 - (core.PY0 + ay)
        return [(u, *self.pt(v, CORE_D + 0.03)) for u, v in ((u0, v1 - ah), (u0 + aw, v1 - ah), (u0 + aw, v1), (u0, v1))]


def front(f, hull):
    """What the Dock has where it meets the Core: (solid to add inside `hull`, cutter)."""
    each = lambda places, r, w0, w1: sum((Pos(u, v, w0) * extrude(Circle(r), amount=w1 - w0) for u, v in places[1:]),
                                         Pos(*places[0], w0) * extrude(Circle(r), amount=w1 - w0))
    (hw, hh, _), lock = HEADER, [(0, V_LOCK)]
    solid = box(-hw / 2 - 2, CV - hh / 2 - 1.3, SEAT, hw / 2 + 2, CV + hh / 2 + 1.3, 0)
    solid += each(BOARD_SCREWS, 2.2, SEAT, 0) + (each(lock, 4.6, LOCK_SEAT, 0) - box(-9, V_LOCK - 9, LOCK_SEAT - 1, 9, CV + 7.9, SEAT))
    cut = box(-hw / 2 - 0.35, CV - hh / 2 - 0.25, SEAT - 0.01, hw / 2 + 0.35, CV + hh / 2 + 0.25, -SKIN)     # insulator
    cut += each(TARGETS, PIN_HOLE / 2, -SKIN - 0.01, 1)
    cut += box(-8.2, PLUG[2] + 1.7, SEAT - 0.01, 12.2, PLUG[2] + 3.9, -1.4)      # the ends of the cable header's pins
    cut += each(BOARD_SCREWS, 0.85, SEAT - 0.01, -0.6)
    cut += each(lock, 2.25, LOCK_SEAT - 0.01, 1) + each([KEY_UV], KEY_ACCESS / 2, -8, 1)
    back, pockets, _ = magnets(f, MAG_UV, MAG_SKIN)
    return (back + f.place(solid)) & hull, f.place(cut) + pockets


def contact_part(f):
    """The contact board from KiCad (its zero corner at u = -21, v = CV + 7.2) with the pin header, which has no model, the
    mated cable plug, the strip's plug in J2 and room for R101, for the overlap check."""
    back = SEAT - BOARD_T
    solids = [Pos(-21.0, CV + 7.2, back) * import_step(str(ROOT / "dock" / "maratus-dock-contact-pcb.step"))]
    (hw, hh, ht), (pw, ph, pv, pu) = HEADER, PLUG
    solids += [box(-hw / 2, CV - hh / 2, SEAT, hw / 2, CV + hh / 2, SEAT + ht),
               box(pu - pw / 2, pv, back - dock.PLUG_THT, pu + pw / 2, pv + ph, back),
               box(5.5, CV + 30.5, back - 5.5, 15.5, CV + 35.5, back - 0.4), box(-10.7, CV - 3.4, back - 0.5, -8.3, CV - 2.4, back)]
    solids += [box(u - PIN / 2, v - PIN / 2, SEAT - PIN_TAIL, u + PIN / 2, v + PIN / 2, SEAT + ht + PIN_L) for u, v in TARGETS]
    return f.place(Compound(children=solids))


def lock_screw(f):
    """M4 x 10 with its head on the boss: how far it goes into the Core is checked in build()."""
    d, h = LOCK_HEAD
    return f.place(Pos(0, V_LOCK, LOCK_SEAT - h) * extrude(Circle(d / 2), amount=h) + Pos(0, V_LOCK, LOCK_SEAT) * extrude(Circle(1.6), amount=LOCK_L))


class Board:
    """The base board under its pillars. zb = the plate's upper face."""

    def __init__(self, zb):
        self.zb, self.top = zb, zb + SHELF_H + BASE["t"]      # the board's top face

    @staticmethod
    def xy(x, y):
        """Base board (KiCad x, y) -> Dock (x, y)."""
        return ORIGIN[0] - x, ORIGIN[1] + y

    def kblock(self, x0, y0, x1, y1, z0, z1):
        (ax, ay), (bx, by) = self.xy(x0, y0), self.xy(x1, y1)
        return block(bx, ay, z0, ax, by, z1)

    def pillars(self, hull):
        """(What the shell gains, the pilot holes.) They end at the shell's sloped top."""
        solid = [self.kblock(*r, self.top, self.top + BIG / 4) for _, r in PILLARS]
        holes = [Pos(*self.xy(*q), self.top - 1) * extrude(Circle(0.85), amount=9.0) for q, _ in PILLARS]
        return sum(solid[1:], solid[0]) & hull, sum(holes[1:], holes[0])

    def board(self):
        """The base board from KiCad with envelopes for the jack, the header with its plug, the two coils, the leadless IC and
        the four M2 x 6 pan heads under it."""
        t, z = BASE["t"], self.top
        solids = [Pos(*self.xy(0, 0), z - t) * Rot(0, 0, 180) * import_step(str(ROOT / "dock" / "maratus-dock-base-pcb.step"))]
        for r, h in (((28.86, 30.6, 44.96, 56.0), JACK_H), ((19.7, 18.8, 42.6, 24.3), dock.PLUG_THT), ((16.6, 9.8, 22.6, 15.4), 3.1),
                     ((17.1, 29.7, 23.1, 35.3), 3.1), ((1.8, 6.8, 4.9, 10.0), .80)):
            solids.append(self.kblock(*r, z, z + h))
        solids += [Pos(*self.xy(*q), z - t - 1.6) * extrude(Circle(2.0), amount=1.6) for q, _ in PILLARS]
        return Compound(children=solids)

    def cables(self):
        """name -> (x, z of the middle, notch width, plug size, diameter, y where the plug starts)."""
        for name, (dz, notch, plug, dia) in CABLES.items():
            yield name, USB[0], self.top + dz, notch, plug, dia, USB[1]

    def cable_parts(self, y_end):
        """Mated plug and straight cable up to y_end, as envelopes."""
        lying = lambda x, y, z, face, length: Pos(x, y, z) * Rot(-90, 0, 0) * extrude(face, amount=length)
        return {f"cable-{name}": lying(x, y, z, RectangleRounded(pw, ph, 1.5), pl) + lying(x, y + pl - 0.1, z, Circle(dia / 2), y_end - y - pl)
                for name, x, z, _, (pw, ph, pl), dia, y in self.cables()}


def light(f, outline, behind):
    """The light line: (what the shell gains, what it loses, the ring, the strip's envelope), all placed in the Dock."""
    def prism(a, w0, w1):                            # inside the channel's contour, a deep from the Dock's outer face
        return f.place(Pos(0, (CORE_H - L_REAR) / 2, w0) * extrude(
            RectangleRounded(CORE_W - 2 * a, CORE_H - L_REAR - 2 * a, core.R_OUT - a), amount=w1 - w0))
    hull = outline(0, -120, 0) & behind(0)
    gain = (outline(0, L_FLOOR - L_FLOOR_T, 0) & behind(0)) - prism(L_END, -20, 1)
    lose = prism(L_WALL, L_FLOOR, 1) - prism(L_IN, -20, 2)
    lose += (outline(1, L_BAND, 1) - prism(L_IN, -20, 2))
    a, end, top, w = CORE_W / 2 - L_IN, CORE_H - L_REAR - L_IN, (CORE_H - L_REAR) / 2, (L_FLOOR - L_FLOOR_T - 0.1, L_FLOOR + 0.1)
    for sg in (-1, 1):                                   # the tape's slots: left, right, rear
        m, n = top + sg * FOIL_AT, sg * FOIL_AT
        lose += f.place(box(-a - L_FOIL, m - FOIL_W / 2, w[0], -a, m + FOIL_W / 2, w[1]))
        lose += f.place(box(a, m - FOIL_W / 2, w[0], a + L_FOIL, m + FOIL_W / 2, w[1]))
        lose += f.place(box(n - FOIL_W / 2, end, w[0], n + FOIL_W / 2, end + L_FOIL, w[1]))
    x = CORE_W / 2 - L_IN
    lose += f.place(box(x - L_END + L_IN - 0.5, L_WIRES[0], L_FLOOR, x + 0.5, L_WIRES[1], -2.2))
    (b0, b1), lip = L_BLADE, core.Z_TOP - core.Z_REAR
    seat = Pos(0, CORE_H / 2, -LIP_PLAY) * extrude(RectangleRounded(CORE_W + 2 * LIP_PLAY, CORE_H + 2 * LIP_PLAY, core.R_OUT + LIP_PLAY), amount=lip)
    seat = f.place(fillet(seat.edges().group_by(Axis.Z)[0], 2.5 + LIP_PLAY))        # the Core with its play
    ring = ((outline(0, L_BAND + 0.05, 0) & behind(0)) + outline(0, -0.01, LIP_H)) - prism(L_IN - 0.15, -20, 5)
    ring += prism(b0, L_FLOOR + 0.1, L_BAND + 0.1) - prism(b1, -20, 5)
    strip = prism(L_STRIP[0], L_FLOOR + 0.1, L_FLOOR + 0.1 + STRIP_W) - prism(L_STRIP[1], -20, 5)
    return gain & hull, lose, ring - seat, strip


def tile():
    """D: the Core lies on a wedge of its own outline, its glass 25 degrees from the table, its bottom edge in front.
    The wedge is a 2.2 mm shell on an orange 3 mm base plate; its rear wall leans back towards the foot."""
    # thick 13: the shape the owner printed; the contact board and its plug reach 13.1 mm behind the face
    tilt, thick, plate_t, wall = 25.0, 13.0, 3.0, 2.2
    f = Frame(90 - tilt, CORE_D * math.sin(math.radians(tilt)), thick * math.cos(math.radians(tilt)))
    y_top, z_top = f.pt(CORE_H, 0)
    angle = math.degrees(math.atan2(LEAN, z_top))
    outline = lambda grow, w0, w1: f.place(Pos(0, CORE_H / 2, w0) * extrude(
        RectangleRounded(CORE_W + 2 * grow, CORE_H + 2 * grow, core.R_OUT + grow), amount=w1 - w0))
    behind = lambda t: Pos(0, y_top, z_top) * Rot(angle, 0, 0) * block(-BIG, -2 * BIG, -BIG, BIG, -t, BIG)   # in front of the rear face, t inside
    y_rear = lambda z: y_top + LEAN * (1 - z / z_top)
    solid = outline(0, -120, 0) & behind(0) & above(0)
    plate, hull = solid & block(-BIG, -BIG, 0, BIG, BIG, plate_t), solid & above(plate_t)
    cav = outline(-wall, -120, -wall) & behind(REAR_WALL) & above(plate_t - 1)
    shell = hull - cav
    add, cutter = front(f, hull)
    gain, lose, ring, strip = light(f, outline, behind)
    shell += add + gain
    d = Board(plate_t)
    pillars, pilots = d.pillars(hull)
    shell += pillars
    yf = shell.bounding_box().min.Y                                      # the plate's hooks at the front, their ledges in the shell
    y_in = min(v.Y for v in (cav & block(-1, -BIG, plate_t, 1, BIG, plate_t + 1.6)).vertices())
    for sgn in (-1, 1):
        xs = sorted(sgn * x for x in HOOK_X)
        ledge = y_in + HOOK_LIP + 2.4                            # the light channel hangs down in front of the lip
        tread = block(xs[0] - 1, yf, plate_t, xs[1] + 1, ledge, plate_t + 1.6)     # sloped at its end, so the plate tilts off
        shell += (tread - Pos(0, ledge - 2.6, plate_t + 1.6) * Rot(-28, 0, 0) * block(-BIG, 0, 0, BIG, 9, 9)) & hull
        plate += block(xs[0], ledge + 0.3, plate_t - 0.1, xs[1], ledge + 2.8, plate_t + 3.6)
        plate += block(xs[0], ledge - HOOK_LIP, plate_t + 1.8, xs[1], ledge + 2.8, plate_t + 3.6)
    xi, (a0, a1) = CORE_W / 2 - wall, ARM_Y
    for sgn in (-1, 1):                                                  # the plate's spring arms, their ledges in the shell
        bar = lambda x0, y0, z0, x1, y1, z1: block(min(sgn * x0, sgn * x1), y0, z0, max(sgn * x0, sgn * x1), y1, z1)
        xo = xi - CATCH - 0.6                                            # the arm's outer face; the ledge ends 0.3 mm beside it
        plate -= bar(xo - ARM_T - 2.0, a0, -1, xo + 0.8, a1 + 0.8, BIG / 4)
        plate -= bar(xo, a1 - 8.0, -1, xo + 2.4, a1 + 0.8, BIG / 4)      # for the finger nail
        plate += bar(xo - ARM_T, a0 - 5.0, 0, xo, a1, ARM_H)
        tooth = bar(xo - 0.1, a1 - 9.0, plate_t + 2.4, xo + CATCH, a1, ARM_H)
        tooth -= Pos(sgn * (xo + CATCH), (a0 + a1) / 2, ARM_H) * Rot(0, 45, 0) * Box(2.0, BIG, 2.0)
        plate += tooth
        ledge = bar(xo + 0.3, a1 - 10.0, plate_t, xi + 1, a1 + 1.0, plate_t + 2.2)
        shell += (ledge - Pos(sgn * (xo + 0.3), (a0 + a1) / 2, plate_t) * Rot(0, 45, 0) * Box(1.0, BIG, 1.0)) & hull
    (jx, _, jy), (jw, jh) = JACK, JACK_CUT                               # the jack's opening; its plug fills it, level with the wall
    opening = block(jx - jw / 2, jy - 6, d.top - 0.3, jx + jw / 2, jy + 9, d.top - 0.3 + jh)
    assert y_rear(d.top + JACK_H) - jy > 0.8, "the jack stands out of the leaning wall"
    shell -= block(jx - jw / 2, jy - 6, plate_t - 1, jx + jw / 2, jy + 9, d.top - 0.3 + jh)
    lan_plug = block(jx - jw / 2 + 0.15, jy + 0.1, d.top - 0.15, jx + jw / 2 - 0.15, jy + 9, d.top - 0.45 + jh) & behind(0)
    lan_plug += block(jx - 5.5, jy - 7.0, d.top + 1.6, jx + 5.5, jy + 0.2, d.top + 7.6)
    lan_plug -= Pos(jx + jw / 2, y_rear(d.top + 7), d.top + 6.8) * Rot(90, 0, 0) * extrude(Circle(1.6), amount=1.5, both=True)   # for a finger nail
    yj = y_rear(6) - 3.0                                                 # the filler under the jack
    pegs = lambda grow: [block(jx + dx - 1.5 - grow, yj + 0.6 - grow, plate_t - 2.0 - grow, jx + dx + 1.5 + grow, yj + 2.6 + grow, plate_t + 0.5)
                         for dx in (-5.0, 5.0)]
    filler = block(jx - jw / 2 + 0.15, yj, plate_t, jx + jw / 2 - 0.15, jy + 12, d.top - 0.45) & behind(0)
    for hole, peg in zip(pegs(0.1), pegs(0)):
        plate, filler = plate - hole, filler + peg
    fillers = {"filler-lan": filler}
    d.locks = {}
    for name, x, z, notch, plug, dia, yu in d.cables():                   # the notch and the cable's lock
        yi, r = y_rear(z) - REAR_WALL, notch / 2
        shell -= block(x - r, yi - 1.5, plate_t - 1, x + r, yi + 12, z) + Pos(x, yi + 6, z) * Rot(90, 0, 0) * extrude(Circle(r), amount=7.5, both=True)
        bed = block(x - r, yu, z, x + r, yi + 20, z + 20) + Pos(x, yi, z) * Rot(90, 0, 0) * extrude(Circle(dia / 2 + 0.1), amount=60, both=True)
        tongue = block(x - r + 0.15, yi - 1.0, plate_t + 0.1, x + r - 0.15, yi + 12, z) & behind(0) - behind(REAR_WALL + 0.5)

        def lock(length):
            body = block(x - LOCK_W, yu + length, plate_t + 0.1, x + LOCK_W, yi + 20, z + plug[1] / 2 - 0.3) & behind(REAR_WALL + 0.15)
            return body + tongue - bed
        fillers["usb-lock"] = lock(plug[2] + 0.1)
        d.locks = {n: lock(n) for n in LOCK_SET}
    shell -= cutter + lose + pilots
    y_front = plate.bounding_box().min.Y
    plate = feet(plate, [(sgn * (CORE_W / 2 - 17.0), y) for sgn in (-1, 1) for y in (y_front + 8.0, y_rear(0) - 14.0)])
    printed = {"shell": (shell, "body"), "plate": (plate, "accent"), "light-ring": (ring, "clear")}
    note = (f"wedge {CORE_W:.1f} wide, {y_rear(0):.1f} deep at the foot, {y_top:.1f} at the top, {z_top:.1f} mm high; glass "
            f"{tilt:.0f} degrees from the table; base plate {plate_t:.0f} mm")
    d.plug, d.fillers, d.strip = lan_plug, fillers, strip
    for name, x, z, _, plug, _, y in d.cables():
        print(f"  {name}: {y_rear(z) - REAR_WALL - y:.1f} mm from the port to the rear wall, plug {plug[2]:.1f}")
    return f, d, printed, note


VARIANTS = {"tile": tile}


def overlap(a, b):
    return sum(h.volume for h in (s & t for s in a.solids() for t in b.solids()) if h)


def build(name):
    out = ROOT / f"dock-{BODY}-{name}"
    out.mkdir(parents=True, exist_ok=True)
    f, d, printed, note = VARIANTS[name]()
    parts = {**{k: p for k, (p, _) in printed.items()}, **d.cable_parts(130.0), **f.core(),
             "dock-magnets": magnets(f, MAG_UV, MAG_SKIN)[2], "base-board": d.board(), "lan-plug": d.plug, **d.fillers, "led-strip": d.strip,
             "dock-contact": contact_part(f), "lock-screw": lock_screw(f)}
    into = LOCK_SEAT + LOCK_L                                               # of the screw, from the Core's rear face
    assert 3.5 < into < m.LOCK_HOLE[1] - 0.3, f"M4 x 10 goes {into:.1f} mm into the Core"
    for key in [*printed, "lan-plug", *d.fillers]:
        part = parts[key]
        assert part.is_valid and len(part.solids()) == 1, f"{key}: {len(part.solids())} solids"
        bb = part.bounding_box()
        print(f"{BODY} {name} {key}: {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm, {part.volume / 1000:.1f} cm3")
        export_step(part, str(out / f"maratus-dock-{BODY}-{name}-{key}.step"))
    for key, part in parts.items():
        export_stl(part, str(out / f"{key}.stl"), tolerance=0.03, angular_tolerance=0.2)
    (out / "usb-lock-set").mkdir(exist_ok=True)
    for n, part in d.locks.items():
        assert part.is_valid and len(part.solids()) == 1, f"lock {n}: {len(part.solids())} solids"
        export_stl(part, str(out / "usb-lock-set" / f"lock-{n}.stl"), tolerance=0.03, angular_tolerance=0.2)
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if {a, b} <= {k for k in parts if k.startswith("core-")} or {a, b} == {"lan-plug", "base-board"}:   # its stub goes into the jack
                continue
            v = overlap(parts[a], parts[b])
            assert v < 0.05, f"{BODY} {name}: {a} collides with {b} ({v:.2f} mm3)"
    print(f"  no overlap between any two of: {', '.join(names)}")
    allbb = Compound(children=list(parts.values())).bounding_box()
    print(f"  docked: {allbb.size.X:.1f} wide, {allbb.size.Y:.1f} deep, {allbb.max.Z:.1f} mm high; {note}")
    export_step(Compound(children=list(parts.values())), str(out / f"maratus-dock-{BODY}-{name}-assembly.step"))
    mats = {**{k: mat for k, (_, mat) in printed.items()}, "cable-usb": "dark", "lan-plug": "body", "usb-lock": "body", "filler-lan": "body", "led-strip": "dark", "core-body": "body", "core-panel": "glass",
            "core-magnets": "steel", "dock-magnets": "steel", "base-board": "dark", "dock-contact": "dark", "lock-screw": "steel",
            "core-socket": "dark", "core-key": "body"}
    mats = {k: v for k, v in {**mats, "core-lens": "glass"}.items() if k in parts}
    scene = {"parts": mats, "screen": f.screen(),
             "size": [round(allbb.size.X, 1), round(allbb.max.Y, 1), round(allbb.max.Z, 1)]}
    (out / "scene.json").write_text(json.dumps(scene, indent=1))


if __name__ == "__main__":
    for variant in [a for a in sys.argv[1:] if a in VARIANTS] or VARIANTS:
        build(variant)
