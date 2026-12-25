#!/usr/bin/env python3
"""Maratus Dock, print prototypes for the Core E5 (tools/mech.py, tools/enclosure.py). One look, D TILE (owner,
2026-12-13): the Core lies on a wedge of its own outline, 25 degrees from the table.

  out/tools/cadenv/bin/python tools/dock_print.py  -> mechanical/dock-lens-tile/

Made to print and to try the look and the fit with a printed Core. Inside the Dock:
- The contacts: a standard 2 x 12 pin header at 2.54 mm (XFCN PZ254V-12-24P, LCSC C492429,
  docs/reference/xfcn_pz254v-12-24p.pdf: pins 0.64 mm square, 6.0 mm over an insulator 5.0 mm wide and 2.5 mm high, tails
  3.0 mm, 3 A) on the contact board. The insulator lies behind a 1.0 mm skin of the Dock's face, the pins go through it and
  stand 5.0 mm out: 4.4 mm into the Core's socket, 0.6 mm short of the Core's board. The board is screwed to the inside of
  the face with four M2 x 4; a ready-made 8-way JST PH cable goes from its back to the base board. A Core turned by half a
  turn meets the pins with its solid rear face.
- The lock (owner, 2026-12-24): an M4 x 10 socket head screw (ISO 4762) from the inside into the Core's brass insert.
- Four pockets, each for a stack of two 10 x 2 mm discs, opposite the Core's magnets, closed at the front by 0.5 mm.
- A round hole over the Core's user key (owner, 2026-12-24): with the base plate off, a finger presses the key; the lock
  stays closed.
- The light line (owner, 2026-12-24: in the Dock, not in the Core): an LED strip 2.7 mm wide stands in a channel in the
  shell's upper edge and shines into a ring of clear plastic. The ring drops in from above and is the Dock's upper rim; its
  lip rises LIP_H into the round of the Core's rear edge, so no gap shows between the two, and the Core holds it down.
- USB-C is inside, LAN outside (owner, 2026-12-24): everybody needs the power cable and nobody but the installer is to take
  it out; the network is optional, its jack stands in the rear wall and has a plug. The USB-C cable leaves straight through a
  notch in the rear wall, open at the bottom: it is laid in, and a black filler on the orange plate closes the notch under it. A
  cable tie round a bridge in the shell takes the pull off the plug. The rear wall leans: the foot is LEAN mm deeper than the
  top. The plate is held by four M3 x 8 countersunk screws (ISO 14581, Torx) and comes off alone.
Not a tooling design; not printed, not tried. The magnets' pull and the force it takes to plug 24 pins are not measured.
"""
import json
import math
import pathlib
import sys

from build123d import Axis, Circle, Compound, Cone, Pos, RectangleRounded, Rot, export_step, export_stl, extrude, fillet, import_step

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
BOARD_SCREWS = ((-18.5, CV), (18.5, CV), (-13.0, CV + 5.2), (13.0, CV + 5.2))
PLUG = (17.9, 4.5, CV + 2.6)                         # B8B-PH-K-S on its back: width, depth, lower edge (jst_ePH.pdf p.1)
LOCK_HEAD, LOCK_L, LOCK_SEAT = (7.0, 4.0), 10.0, -5.6  # ISO 4762 M4 x 10: head diameter and height; length; the head's seat
KEY_UV = (m.USER_KEY[0] - m.PCB_W / 2, core.OY1 - m.USER_KEY[1])
KEY_ACCESS = 16.0                                    # the finger hole's diameter
# The base board (hardware/dock-base, an L): Dock x = ORIGIN x - KiCad x, Dock y = ORIGIN y + KiCad y.
ORIGIN = (33.1, 38.0)
USB, JACK = (26.5, 63.0), (-3.81, 68.6, 94.0)       # x and mouth; middle, back and face
HOLES = ((3.0, 12.0), (17.0, 21.0), (21.1, 50.5))   # KiCad x, y of the board's M2 holes
# The tray under it (KiCad x0, y0, x1, y1), clear of the jack's pins and pegs; pockets (and a depth) for the USB-C legs, the
# header's pins and the parts on the board's back.
TRAY = ((0.3, 9.0, 5.5, 24.8), (5.5, 14.2, 22.8, 24.8), (13.9, 24.0, 26.0, 53.4), (22.0, 19.2, 45.9, 27.0), (25.0, 47.9, 45.9, 53.4))
POCKETS = ((1.2, 16.6, 12.0, 23.6, 1.8), (3.9, 13.6, 8.5, 16.9, 1.9), (11.0, 18.55, 13.7, 20.6, 1.2), (4.9, 9.15, 7.55, 11.65, 1.2),
           (24.9, 19.0, 41.5, 22.7, 2.6), (26.2, 47.0, 29.8, 49.3, 1.4))
# Its arms to the side walls (y0, y1, side) and the tab at the rear wall, the pillars they are screwed to with M2 x 8.
ARMS, ARM_END, TAB = ((49.0, 54.5, 1), (57.0, 62.5, 1), (57.0, 62.8, -1)), 40.6, (-19.5, 86.0, -12.0, 92.0)
JACK_W, JACK_H, JACK_CUT = 16.1, 13.55, (16.7, 14.1)  # wurth_7499010121A.pdf p.1; its opening in the wall
LEAN, REAR_WALL = 12.0, 2.4
# Cables: height of the cable's middle, notch width, plug envelope (width, height, length), cable diameter.
# USB-C overmould 12.35 x 6.5 mm is the USB-IF's largest; the lengths are assumptions: measure the real cables.
CABLES = {"usb": (1.63, 5.2, (12.35, 6.5, 26.0), 4.5)}
TIE = (8.0, 7.0, 5.0)                                # the bridge for the cable tie: width, depth, height
# Recess for a self-adhesive bumper under the Dock (owner, 2026-11-21: they must not slide; little height): 3M Bumpon
# SJ5302, clear, 7.9 mm across and 2.2 mm high, so 1.0 mm stands out of a 1.2 mm deep recess.
FOOT = (8.4, 1.2)
# The light line; depths from the Dock's outer face: the shell's wall outside the channel, the ring's blade, the LEDs' tops
# and the back of the strip's tape, the channel's inner face, the end of its inner wall. Strip: BTF-Lighting 0807SMD WS2812B,
# 5 V, 160 per metre, 2.7 mm wide (the shop's data); its thickness, 1.30 mm, is assumed.
L_WALL, L_BLADE, L_STRIP, L_IN, L_END = 0.9, (1.05, 2.25), (2.55, 3.85), 4.1, 5.4
L_REAR = 1.35                                        # the channel stays straight where the rear wall leans: this much deeper there
L_BAND, L_FLOOR, L_FLOOR_T, STRIP_W = -1.4, -6.8, 1.2, 2.7  # w: top of the outer wall, the channel's floor; strip's width
LIP_H, LIP_PLAY = 0.9, 0.15                          # the lip beside the Core's rear edge, which core.body() rounds by 2.5
L_WIRES = (34.0, 46.0)                               # v of the opening for the strip's ends and wires, left side
PILOT = (1.25, 7.0)                                  # pilot hole of an M3 screw into a pillar: radius, depth


def inside(part, probe):
    return (probe - part).volume < 0.01


def check_pilots(hull, places, z0):
    """Each M3 pilot hole, with 0.6 mm of plastic round it, has to stay inside the Dock's outer shape, which is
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
    cut += box(-8.2, PLUG[2] + 1.7, SEAT - 0.01, 8.2, PLUG[2] + 3.9, -1.4)      # the ends of the cable header's pins
    cut += each(BOARD_SCREWS, 0.85, SEAT - 0.01, -0.6)
    cut += each(lock, 2.25, LOCK_SEAT - 0.01, 1) + each([KEY_UV], KEY_ACCESS / 2, -8, 1)
    back, pockets, _ = magnets(f, MAG_UV, MAG_SKIN)
    return (back + f.place(solid)) & hull, f.place(cut) + pockets


def contact_part(f):
    """The contact board from KiCad (its zero corner at u = -21, v = CV + 7.2) with the pin header, which has no model, the
    mated cable plug and room for R101, for the overlap check."""
    back = SEAT - BOARD_T
    solids = [Pos(-21.0, CV + 7.2, back) * import_step(str(ROOT / "dock" / "maratus-dock-contact-pcb.step"))]
    (hw, hh, ht), (pw, ph, pv) = HEADER, PLUG
    solids += [box(-hw / 2, CV - hh / 2, SEAT, hw / 2, CV + hh / 2, SEAT + ht),
               box(-pw / 2, pv, back - dock.PLUG_THT, pw / 2, pv + ph, back), box(-10.7, CV - 3.4, back - 0.5, -8.3, CV - 2.4, back)]
    solids += [box(u - PIN / 2, v - PIN / 2, SEAT - PIN_TAIL, u + PIN / 2, v + PIN / 2, SEAT + ht + PIN_L) for u, v in TARGETS]
    return f.place(Compound(children=solids))


def lock_screw(f):
    """M4 x 10 with its head on the boss: how far it goes into the Core is checked in build()."""
    d, h = LOCK_HEAD
    return f.place(Pos(0, V_LOCK, LOCK_SEAT - h) * extrude(Circle(d / 2), amount=h) + Pos(0, V_LOCK, LOCK_SEAT) * extrude(Circle(1.6), amount=LOCK_L))


class Tray:
    """The base board's tray. zb = its bottom, on the plate."""

    def __init__(self, zb):
        self.zb, self.top = zb, zb + SHELF_H + BASE["t"]      # the board's top face

    def arms(self):
        """Per arm: its box (x0, y0, x1, y1), the pillar's box, screw (x, y)."""
        for y0, y1, side in ARMS:
            x0, wall = (32.0, CORE_W / 2) if side > 0 else (-12.4, -CORE_W / 2)
            end, pillar = side * ARM_END, side * (ARM_END - 6.4)
            yield (min(x0, end), y0, max(x0, end), y1), (min(pillar, wall), y0, max(pillar, wall), y1), (side * (ARM_END - 3.2), (y0 + y1) / 2)
        x0, y0, x1, y1 = TAB
        yield TAB, (x0, y0, x1 - 1.6, y1 + 8), ((x0 + x1) / 2 - 0.8, (y0 + y1) / 2)

    @staticmethod
    def xy(x, y):
        """Base board (KiCad x, y) -> Dock (x, y)."""
        return ORIGIN[0] - x, ORIGIN[1] + y

    def kblock(self, x0, y0, x1, y1, z0, z1):
        (ax, ay), (bx, by) = self.xy(x0, y0), self.xy(x1, y1)
        return block(bx, ay, z0, ax, by, z1)

    def part(self):
        zb, h = self.zb, SHELF_H
        solids = [self.kblock(*r, zb, zb + h) for r in TRAY]
        solids += [block(a[0], a[1], zb, a[2], a[3], zb + h - 0.2) for a, _, _ in self.arms()]
        part = sum(solids[1:], solids[0])
        for *r, depth in POCKETS:
            part -= self.kblock(*r, zb + h - depth, zb + h + 1)
        for x, y in (self.xy(*q) for q in HOLES):    # M2 pilot holes for the board's screws
            part -= Pos(x, y, zb + 0.2) * extrude(Circle(0.85), amount=h)
        for _, _, (x, y) in self.arms():
            part -= Pos(x, y, zb) * extrude(Circle(1.15), amount=h) + Pos(x, y, zb + 0.6) * Cone(1.95, 0.75, 1.2)
        return part

    def board(self):
        """The base board from KiCad with envelopes for the jack, the header with its plug and the three leadless ICs."""
        t, z = BASE["t"], self.top
        solids = [Pos(*self.xy(0, 0), z - t) * Rot(0, 0, 180) * import_step(str(ROOT / "dock" / "maratus-dock-base-pcb.step"))]
        for r, h in (((28.86, 30.6, 44.96, 56.0), JACK_H), ((23.7, 18.8, 42.6, 24.3), dock.PLUG_THT), ((6.51, 7.43, 8.21, 9.13), .50),
                     ((6.16, 11.52, 8.26, 13.12), .70), ((12.17, 20.15, 14.27, 22.25), .80)):
            solids.append(self.kblock(*r, z, z + h))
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
    x = -CORE_W / 2 + L_IN
    lose += f.place(box(x - 0.5, L_WIRES[0], L_FLOOR, x + L_END - L_IN + 0.5, L_WIRES[1], -2.2))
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
    d = Tray(plate_t)
    screws = [(sgn * (CORE_W / 2 - wall - 3.4), y) for sgn in (-1, 1) for y in (22.0, y_rear(8) - REAR_WALL - 4.5)]
    check_pilots(hull, screws, plate_t)
    for x, y in screws:                                                  # M3 countersunk (ISO 14581), head 5.5 mm
        shell += block(x - 3.4, y - 3.6, plate_t, x + 3.4, y + 3.6, plate_t + 9) & hull
        shell -= Pos(x, y, plate_t) * extrude(Circle(PILOT[0]), amount=PILOT[1])
        plate -= Pos(x, y, 0) * extrude(Circle(1.7), amount=plate_t) + Pos(x, y, 0.8) * Cone(3.0, 1.4, 1.6)
    top = plate_t + SHELF_H - 0.2
    for _, (x0, y0, x1, y1), (x, y) in d.arms():                         # a pillar over each arm of the tray, out of the nearest wall
        shell += block(x0, y0, top + 0.05, x1, y1, top + 9) & hull
        shell -= Pos(x, y, top) * extrude(Circle(0.85), amount=7.5)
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
    for name, x, z, notch, plug, dia, _ in d.cables():                    # the bridge for the tie, the notch, the plate's tongue
        yi, (tw, td, th), r, up = y_rear(z) - REAR_WALL, TIE, notch / 2, plug[1] / 2 + 0.3
        shell += block(x - tw / 2, yi - td, z + up, x + tw / 2, yi + 1.0, z + up + th) & hull
        shell -= block(x - tw, yi - td + 1.5, z + up + 1.6, x + tw, yi - td + 5.0, z + up + 3.4)
        shell -= block(x - r, yi - 1.5, plate_t - 1, x + r, yi + 12, z) + Pos(x, yi + 6, z) * Rot(90, 0, 0) * extrude(Circle(r), amount=7.5, both=True)
        tongue = block(x - r + 0.15, yi - 2.0, plate_t, x + r - 0.15, yi + 12, z) & behind(0) - behind(REAR_WALL + 1.6)
        filler = tongue - Pos(x, yi, z) * Rot(90, 0, 0) * extrude(Circle(dia / 2), amount=20, both=True)
        peg = lambda grow: block(x - 1.25 - grow, y_rear(plate_t) - 3.6 - grow, plate_t - 2.0 - grow, x + 1.25 + grow, y_rear(plate_t) - 1.3 + grow, plate_t + 0.5)
        plate, fillers[f"filler-{name}"] = plate - peg(0.1), filler + peg(0)
    shell -= cutter + lose
    y_front = plate.bounding_box().min.Y
    plate = feet(plate, [(sgn * (CORE_W / 2 - 17.0), y) for sgn in (-1, 1) for y in (y_front + 8.0, y_rear(0) - 14.0)])
    printed = {"shell": (shell, "body"), "plate": (plate, "accent"), "light-ring": (ring, "clear")}
    note = (f"wedge {CORE_W:.1f} wide, {y_rear(0):.1f} deep at the foot, {y_top:.1f} at the top, {z_top:.1f} mm high; glass "
            f"{tilt:.0f} degrees from the table; base plate {plate_t:.0f} mm")
    d.plug, d.fillers, d.strip = lan_plug, fillers, strip
    for name, x, z, _, plug, _, y in d.cables():
        print(f"  {name}: {y_rear(z) - REAR_WALL - y:.1f} mm from the port to the rear wall, {y_rear(z) - REAR_WALL - TIE[1] - y:.1f} to the tie")
    return f, d, printed, note


VARIANTS = {"tile": tile}


def overlap(a, b):
    return sum(h.volume for h in (s & t for s in a.solids() for t in b.solids()) if h)


def build(name):
    out = ROOT / f"dock-{BODY}-{name}"
    out.mkdir(parents=True, exist_ok=True)
    f, d, printed, note = VARIANTS[name]()
    parts = {**{k: p for k, (p, _) in printed.items()}, "tray": d.part(), **d.cable_parts(130.0), **f.core(),
             "dock-magnets": magnets(f, MAG_UV, MAG_SKIN)[2], "base-board": d.board(), "lan-plug": d.plug, **d.fillers, "led-strip": d.strip,
             "dock-contact": contact_part(f), "lock-screw": lock_screw(f)}
    into = LOCK_SEAT + LOCK_L                                               # of the screw, from the Core's rear face
    assert 3.5 < into < m.LOCK_HOLE[1] - 0.3, f"M4 x 10 goes {into:.1f} mm into the Core"
    for key in [*printed, "tray", "lan-plug", *d.fillers]:
        part = parts[key]
        assert part.is_valid and len(part.solids()) == 1, f"{key}: {len(part.solids())} solids"
        bb = part.bounding_box()
        print(f"{BODY} {name} {key}: {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm, {part.volume / 1000:.1f} cm3")
        export_step(part, str(out / f"maratus-dock-{BODY}-{name}-{key}.step"))
    for key, part in parts.items():
        export_stl(part, str(out / f"{key}.stl"), tolerance=0.03, angular_tolerance=0.2)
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
    mats = {**{k: mat for k, (_, mat) in printed.items()}, "tray": "body", "cable-usb": "dark", "lan-plug": "body", "filler-usb": "body", "filler-lan": "body", "led-strip": "dark", "core-body": "body", "core-panel": "glass",
            "core-magnets": "steel", "dock-magnets": "steel", "base-board": "dark", "dock-contact": "dark", "lock-screw": "steel",
            "core-socket": "dark", "core-key": "body"}
    if "core-lens" in parts:
        mats["core-lens"] = "glass"
    scene = {"parts": mats, "screen": f.screen(),
             "size": [round(allbb.size.X, 1), round(allbb.max.Y, 1), round(allbb.max.Z, 1)]}
    (out / "scene.json").write_text(json.dumps(scene, indent=1))


if __name__ == "__main__":
    for variant in [a for a in sys.argv[1:] if a in VARIANTS] or VARIANTS:
        build(variant)
