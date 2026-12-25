#!/usr/bin/env python3
"""Maratus Core enclosure (prototype, 3D-print geometry): one body, the display is its lid, a cover lens over it.

  out/tools/cadenv/bin/python tools/enclosure.py     -> mechanical/core/*.step, *.stl and the lens's .dxf

The lens body (owner, 2026-11-14, after Apple HomeView's screen side): a square with 12 mm corners, and a 1 mm cover
lens with a black border lies over the panel and the walls inside a 1.2 mm rim. It holds the Startek KD040WXFID017
(77.00 x 80.00 x 2.30 mm, no touch, one tail); its lit area (71.86 x 70.18 mm) lies under the lens's window, so the
lenses made to maratus-core-lens.dxf fit. The panel has no cover glass of its own, and its driver and tail sit in the
border under the picture.

Needs build123d (Python 3.12 environment in out/tools/cadenv). Dimensions come from tools/mech.py.
CAD frame: X = PCB x (device seen from the front), Y = -PCB y, Z = 0 on the PCB's part side, +Z towards the display.
Assembly: the M4 insert into its hole from the rear (soldering iron), the magnets into their pockets (glue; which pole: tools/mech.py), the user key into its hole from the inside (key.stl, flange inwards),
antenna onto the floor above the board, PCB tilted in: top edge up by 8 degrees, the USB-C receptacle's mouth into its
hole in the bottom wall, then down onto the four bosses, the rear socket on its back into its opening
(tools/check_insertion.py; M2 x 4 thread-forming screws from the part side; foam lies on the speaker chamber's wall
before), the foam round the speaker, the tail into J2, panel folded down onto the taped shelf, lens taped over it. The rear shows
the socket (or its plug), the lock insert and the key.
Not a tooling design: no draft angles, no sealing, wall strength not analysed, panel and lens are held by tape only.
The STEP files open in FreeCAD (same OpenCascade kernel); the assembly's parts carry names.
"""
import json
import math
import pathlib
import sys

from build123d import (Align, Axis, Box, Circle, Compound, ExportDXF, FontStyle, Plane, Polygon, Pos, Rectangle,
                       RectangleRounded, Rot, Sphere, Text, Unit, export_step, export_stl, extrude, fillet,
                       import_step, loft)

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mech as m  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = OUT = ROOT / "mechanical" / "core"
WALL_BOTTOM, FLOOR_T, PLAY = 1.14, m.FLOOR_T, 0.25
Z_PCB_BACK = -m.PCB_T                                   # -1.2
Z_FLOOR = Z_PCB_BACK - m.STANDOFF                       # -3.89: inside face of the floor
Z_REAR = Z_FLOOR - FLOOR_T                              # -5.49: rear face of the device
Z_PANEL_BACK = m.PART_H + m.GAP_PARTS_PANEL             # 4.5: shelf the panel lies on
Z_GLASS = Z_PANEL_BACK + m.PANEL_T                      # 6.8: the panel's glass surface
SHELF = 1.5                                             # shelf width and height (45 degree wedge, prints unsupported)
R_OUT, RIM, LENS_T = 12.0, 1.2, 1.0                     # outline corners, rim around the lens, lens
EDGE = (R_OUT * (math.sqrt(2) - 1) + RIM) / math.sqrt(2)          # 4.36: the least from a square corner to the outline
Z_TOP = Z_GLASS + LENS_T                                # front face, the lens: 7.8
# Outline: fixed, because the lens and its window follow from it and ten lenses are made to it.
OX0, OY0, OX1, OY1 = -6.293, -15.977, 80.293, 74.59
PY0, PY1 = m.PANEL_Y0, m.PANEL_Y1                       # the panel in the PCB frame
CX0, CX1 = m.PANEL_X0 - PLAY, m.PANEL_X0 + m.PANEL_W + PLAY
CY0, PCY1 = PY0 - PLAY, PY1 + PLAY                      # the panel's cavity
CY1 = OY1 - WALL_BOTTOM                                 # the board's cavity ends here (73.45)
assert abs((m.USER_KEY[0] - OX0) - (m.USER_KEY[1] - OY0)) < 1e-6, "the key is to sit as far from the side as from the top"
assert min(m.PANEL_X0 - OX0, OX1 - m.PANEL_X0 - m.PANEL_W, PY0 - OY0, OY1 - PY1) >= EDGE, "panel corner through the outline"
# USB-C receptacle (GCT_USB4105_drawing.pdf p.1): centre 1.73 mm above the PCB, shell 3.31 mm high, mouth 8.34 x
# 2.56 mm inside. USB_W x USB_H is that mouth plus 0.28 mm all round: the Dock's opening. The Core's holds the shell
# itself (8.94 x 3.16 mm in the board model) with USB_PLAY all round, with full round ends.
USB_Z, USB_W, USB_H, USB_TOP = 1.73, 8.9, 3.1, 3.31
USB_SHELL, USB_PLAY, USB_LEAD = (8.94, 3.16), 0.15, 0.5
MAGNET_SKIN = 0.5                                       # floor left behind a Dock magnet: it cannot be seen from outside
AA_R = 5.0                                              # corners of the lens's window; the picture is rounded to match
# The name (owner, 2026-11-14: it has to be on the product somewhere): printed on the lens, in the middle of the wide
# border under the picture.
MARK, MARK_SIZE = "maratus", 4.6
# The board's parts that have no 3D model, as boxes (written by `tools/pcb.py fab`, from its NO_MODEL)
PLACEHOLDERS = ROOT / "out" / "pcb" / "placeholders.json"


def block(x0, y0, x1, y1, z0, z1, r=0.0):
    """Box given in the PCB frame (y down)."""
    face = RectangleRounded(x1 - x0, y1 - y0, r) if r else Rectangle(x1 - x0, y1 - y0)
    return Pos((x0 + x1) / 2, -(y0 + y1) / 2, z0) * extrude(face, amount=z1 - z0)


def cyl(x, y, d, z0, z1):
    return Pos(x, -y, z0) * extrude(Circle(d / 2), amount=z1 - z0)


def slot(x, y, w, h, z0, z1):
    """Prism with full round ends (w x h), its axis along Z."""
    return Pos(x, -y, z0) * extrude(RectangleRounded(w, h, h / 2 - 0.01), amount=z1 - z0)


def across(x0, x1, outline):
    """Prism from x0 to x1 of an outline given as (PCB y, z) points."""
    face = Plane.YZ * Polygon(*[(-y, z) for y, z in outline], align=None)
    return Pos(x0, 0, 0) * extrude(face, amount=x1 - x0, dir=(1, 0, 0))     # the outline's turn sets no direction


def outline(points, z0, z1):
    """Prism of an outline given as PCB points."""
    return Pos(0, 0, z0) * extrude(Polygon(*[(x, -y) for x, y in points], align=None), amount=z1 - z0, dir=(0, 0, 1))


def chamber(inset=0.0, z1=Z_PCB_BACK - m.CHAMBER_GAP):
    """The speaker chamber's outline as a solid on the floor, `inset` inside its wall's outer face (an L: the corner
    under the speaker and an arm along the left side)."""
    (x0, y0), (x1, _), (_, y1), (x2, _), (_, y2), _ = m.CHAMBER
    g = inset
    part = outline([(x0 + g, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 + g), (x2 - g, y1 + g), (x2 - g, y2 - g), (x0 + g, y2 - g)],
                   Z_FLOOR, z1)
    corner = part.edges().filter_by(Axis.Z).sort_by_distance((x0 + g, -(y2 - g), Z_FLOOR))[0]
    return fillet(corner, m.PCB_R_BOTTOM - x0 - g)      # the board's own corner, or the foam would miss it there


def foam():
    """Soft foam that leads the sound to the holes, cut by hand, drawn at its size in place: a U on the speaker's front rim up
    to the panel and a block either side from the speaker to the bottom wall. Lies in after the board."""
    (x, y), (w, h, t), f = m.SPEAKER, m.SPEAKER_SIZE, m.FOAM
    x0, x1, y0, y1 = x - w / 2, x + w / 2, y - h / 2, y + h / 2
    rim = block(x0, y0, x1, y1, t, Z_PANEL_BACK - m.FPC_T) - block(x0 + f, y0 + f, x1 - f, y1 + 1, 0, 9)
    return Compound(children=[rim, *(block(a, y1, a + f, CY1, 0, Z_PANEL_BACK) for a in (x0, x1 - f))])


def body():
    part = block(OX0, OY0, OX1, OY1, Z_REAR, Z_TOP, r=R_OUT)
    part = fillet(part.edges().group_by(Axis.Z)[0], 2.5)                  # rear edge
    part = fillet(part.edges().group_by(Axis.Z)[-1], 0.4)                 # front rim
    # seat of the lens: the walls' tops are level with the panel's glass
    part -= block(OX0 + RIM, OY0 + RIM, OX1 - RIM, OY1 - RIM, Z_GLASS, Z_TOP + 1, r=R_OUT - RIM)
    part -= block(CX0, CY0, CX1, PCY1, Z_FLOOR, Z_TOP + 1, r=0.5)
    # Below the panel's bottom edge the cavity goes on to the bottom wall, as wide as the board and with its corners
    # (wider, it would break through the body's round corners), from the floor up to the lens: nothing overhangs the
    # board, which goes in from above; the tail and the backlight's lead turn round the panel's edge in it; the steps
    # either side, under the panel's two bottom corners, keep the panel from sliding down.
    part -= block(-0.4, PCY1 - 12, m.PCB_W + 0.4, CY1, Z_FLOOR, Z_GLASS, r=m.PCB_R_BOTTOM + 0.2)
    # Shelf under the panel's edge on the top, left and right walls and in the two bottom corners. A wedge: the
    # tapered void leaves 1.5 mm at the top and nothing at the bottom.
    ring = block(CX0, CY0, CX1, PCY1, Z_PANEL_BACK - SHELF, Z_PANEL_BACK)
    void = Pos((CX0 + CX1) / 2, -(CY0 + PCY1) / 2, Z_PANEL_BACK - SHELF) * extrude(
        Rectangle(CX1 - CX0, PCY1 - CY0), amount=SHELF, taper=45)
    shelf = ring - void
    shelf -= block(CX0 + SHELF, PCY1 - SHELF - 0.2, CX1 - SHELF, PCY1 + 0.2, Z_PANEL_BACK - SHELF, Z_PANEL_BACK)
    part += shelf
    part += chamber() - chamber(m.CHAMBER_WALL)                           # the air behind the speaker
    for x, y in m.HOLES:                                                  # PCB bosses, pilot holes for M2 screws
        part += cyl(x, y, 5.5, Z_FLOOR, Z_PCB_BACK)
        part -= cyl(x, y, 1.7, Z_REAR + 0.5, Z_PCB_BACK)
    for x, y in m.DOCK_LOCK:                                              # lock point: a blind hole for the brass insert
        d, deep = m.LOCK_HOLE
        part += cyl(x, y, m.LOCK_BOSS, Z_FLOOR, Z_REAR + deep + m.LOCK_ROOF)
        part -= cyl(x, y, d, Z_REAR - 0.01, Z_REAR + deep)
    for x, y in m.DOCK_MAGNETS:                                           # glued in from the inside, a collar around each
        part += cyl(x, y, m.MAGNET_D + 2.2, Z_FLOOR, Z_REAR + MAGNET_SKIN + m.MAGNET_T)
        part -= cyl(x, y, m.MAGNET_D + 0.2, Z_REAR + MAGNET_SKIN, Z_PCB_BACK)
    ax, ay, al, aw = m.ANTENNA                                           # 0.4 mm recess that locates the antenna
    part -= block(ax - al / 2 - 0.5, ay - aw / 2 - 0.5, ax + al / 2 + 0.5, ay + aw / 2 + 0.5, Z_FLOOR - 0.4, Z_FLOOR)
    # Rear socket P1: one opening round it, wider towards the top at the floor's inside
    (px, py), (sw, sh, _) = m.SOCKET_PLAY, m.SOCKET
    x0, x1 = m.REAR_PADS[0] - sw / 2 - px, m.REAR_PADS[0] + sw / 2 + px
    y0, y1 = m.REAR_PADS[1] - sh / 2 - py, m.REAR_PADS[1] + sh / 2 + py
    part -= block(x0, y0, x1, y1, Z_REAR - 0.01, Z_FLOOR + 0.01)
    part -= across(x0, x1, [(y0 + 0.01, Z_REAR + 0.6), (y0 + 0.01, Z_FLOOR + 0.01), (y0 - m.SOCKET_LEAD, Z_FLOOR + 0.01)])
    # User key (owner, 2026-12-12): a round hole through the floor; the key (key.stl) goes in from the inside, its
    # flange on the floor's inside face holds it.
    part -= cyl(*m.USER_KEY, m.KEY_HOLE, Z_REAR - 0.01, Z_FLOOR + 0.01)
    part -= cyl(*m.USER_KEY, m.KEY_FLANGE[0] + 0.4, Z_FLOOR - m.KEY_SEAT, Z_FLOOR + 0.01)   # the flange's seat
    # Bottom wall: USB-C opening. The receptacle's shell stands in it, its mouth at the bottom of the plug's seat
    # (owner, 2026-12-24).
    deep = OY1 - m.USB_MOUTH
    assert 0.5 < deep < 1.0 and OY1 - CY1 - deep > 0.5, "USB-C mouth against the wall"
    sw, sh = m.USB_SEAT
    part -= Pos(m.USB_X, -OY1 + deep, USB_Z) * Rot(90, 0, 0) * extrude(RectangleRounded(sw, sh, sh / 2 - 0.01), amount=deep + 1)
    w, h = (v + 2 * USB_PLAY for v in USB_SHELL)
    part -= Pos(m.USB_X, -(CY1 + OY1) / 2, USB_Z) * Rot(90, 0, 0) * extrude(
        RectangleRounded(w, h, h / 2 - 0.01), amount=WALL_BOTTOM / 2 + 0.3, both=True)
    # 0.1 mm behind the mouth it widens towards the inside: the shell goes in tilted (tools/check_insertion.py)
    part -= loft([Pos(m.USB_X, -y, USB_Z) * Rot(90, 0, 0) * RectangleRounded(w + 2 * g, h + 2 * g, h / 2 + g - 0.01)
                  for y, g in ((m.USB_MOUTH - 0.1, 0), (CY1 - 0.01, USB_LEAD))])
    # Sound holes (bottom option A): a row of round holes either side of the USB-C opening, mirrored, at its height;
    # the speaker lies behind the left row.
    n, d, pitch = m.SOUND_HOLES
    for cx in m.SOUND_ROWS:
        for k in range(n):
            part -= Pos(cx + (k - (n - 1) / 2) * pitch, -(CY1 + OY1) / 2, USB_Z) * Rot(90, 0, 0) * extrude(
                Circle(d / 2), amount=(OY1 - CY1) / 2 + 0.3, both=True)
    return part


def key(h=m.SWITCH_H_MAX + 0.02, label=None):
    """The user key, to print (mech.USER_KEY): face 0.10 mm behind the rear face, the flange in its 0.2 mm seat in
    the floor's inside face, a nub towards the KMR231G's plunger. The switch is 1.9 +/-0.2 mm high (ck_kmr2.pdf p.2)
    and travels 0.25 mm to the click, so the default nub is drawn for the tallest one, 0.02 mm short of its plunger: no
    preload that could hold the switch pressed; 0.22 mm of free play at the nominal height, 0.42 at the lowest, which
    rattles. The trial keys of mech.KEY_SET end at the plunger of a switch h mm high and carry `label` engraved on
    their inside face. The face has a spherical finger dish (mech.KEY_DISH, owner 2026-12-13); its rim stays 0.10 mm
    behind the rear face."""
    x, y = m.USER_KEY
    (fd, ft), top = m.KEY_FLANGE, Z_PCB_BACK - h
    z0 = Z_FLOOR - m.KEY_SEAT
    nub = top - (z0 + ft)
    assert nub > 0.05, f"no room for the key's nub ({nub:.2f} mm)"
    face, (dd, dh) = Z_REAR + m.KEY_RECESS, m.KEY_DISH
    assert dd < m.KEY_D and face + dh < z0 - 0.5, "the dish leaves too little of the key"
    r = ((dd / 2) ** 2 + dh ** 2) / (2 * dh)           # the sphere through the dish's rim and its bottom
    part = (cyl(x, y, m.KEY_D, face, z0) + cyl(x, y, fd, z0, z0 + ft)
            + cyl(x, y, 2.0, z0 + ft, top)) - Pos(x, -y, face + dh - r) * Sphere(r)
    if label:   # 0.25 mm deep on the inside face, beside the nub, read from inside
        part -= Pos(x, -y - 3.3, z0 + ft - 0.25) * extrude(
            Text(label, 1.8, font="Noto Sans", font_style=FontStyle.BOLD, align=(Align.CENTER, Align.CENTER)), amount=0.3)
    return part


def mark():
    return Text(MARK, MARK_SIZE, font="Noto Sans", font_style=FontStyle.BOLD, align=(Align.CENTER, Align.CENTER))


def magnets():
    z = Z_REAR + MAGNET_SKIN
    return Compound(children=[cyl(x, y, m.MAGNET_D, z, z + m.MAGNET_T) for x, y in m.DOCK_MAGNETS])


def lens_outline():
    """(x0, y0, x1, y1, r) of the lens with 0.1 mm play in its seat, and of its clear window over the lit area."""
    ax, ay, aw, ah = m.PANEL_AA
    return ((OX0 + RIM + 0.1, OY0 + RIM + 0.1, OX1 - RIM - 0.1, OY1 - RIM - 0.1, R_OUT - RIM - 0.1),
            (m.PANEL_X0 + ax, PY0 + ay, m.PANEL_X0 + ax + aw, PY0 + ay + ah, AA_R))


def mark_front():
    """(x, y) of the name's centre on the lens: the middle of the border under the picture."""
    ax, ay, aw, ah = m.PANEL_AA
    return (OX0 + OX1) / 2, (PY0 + ay + ah + OY1 - RIM) / 2


# The tail's end: 2.5 mm of its 5.0 mm stiffener stand out of J2 towards the second fold (tools/mech.py), flat.
# ASSUMED: J2, 1.0 mm high, takes the 0.30 mm end in its middle.
END_Z = (0.35, 0.65)


def tail():
    """The panel's tail as Startek folds it (KD040WXFID017.pdf p.6), then folded a second time back to J2."""
    t, x0, zb = m.FPC_T, m.PANEL_X0, Z_PANEL_BACK
    wc, ww, wl = m.TAIL_WIDE
    half = m.LCD_TAIL_W / 2
    # round the panel's bottom edge, the neck and the backlight's lead: as high as the panel (where on the edge they
    # leave it is not dimensioned)
    out = [block(x0 + a, PY1, x0 + b, PY1 + m.TAIL_BEND, zb - t, Z_GLASS) for a, b in (m.TAIL_NECK, m.TAIL_BL_LEAD)]
    out.append(block(x0 + wc - ww / 2, PY1 - wl, x0 + wc + ww / 2, PY1, zb - t, zb))       # flat on the panel's back
    out.append(block(m.LCD_TAIL_X - half, m.TAIL_FOLD_Y, m.LCD_TAIL_X + half, PY1 - wl, zb - t, zb))
    y_end = m.FFC_MOUTH_Y - 2.5                                          # back from the fold, under the first run
    out.append(across(m.LCD_TAIL_X - half, m.LCD_TAIL_X + half, [
        (m.TAIL_FOLD_Y, zb - t), (m.TAIL_FOLD_Y, zb - 2 * t), (y_end, END_Z[1] - t), (y_end, END_Z[1])]))
    out.append(block(m.LCD_TAIL_X - half, y_end, m.LCD_TAIL_X + half, m.FFC_MOUTH_Y, *END_Z))
    return Compound(children=out)


def dummies():
    out = {"panel-dummy": block(m.PANEL_X0, PY0, m.PANEL_X0 + m.PANEL_W, PY1, Z_PANEL_BACK, Z_GLASS)}
    pcb = (block(0, 0, m.PCB_W, m.PCB_H - 10, Z_PCB_BACK, 0, r=m.PCB_R)
           + block(0, 20, m.PCB_W, m.PCB_H, Z_PCB_BACK, 0, r=m.PCB_R_BOTTOM))
    for x, y in m.HOLES:     # so a printed stand-in can be screwed onto the bosses
        pcb -= cyl(x, y, m.HOLE_D, Z_PCB_BACK, 0)
    out["pcb-dummy"] = pcb
    # the rear socket (kinghelm_kh-2.54fh-2x12p-h5.0.pdf): body on the board's back, tails through it to the part side
    (sx, sy), (sw, sh, st) = m.REAR_PADS, m.SOCKET
    td, tl = m.SOCKET_TAIL
    out["targets-dummy"] = Compound(children=[
        block(sx - sw / 2, sy - sh / 2, sx + sw / 2, sy + sh / 2, Z_PCB_BACK - st, Z_PCB_BACK),
        *(cyl(x, y, td, Z_PCB_BACK, Z_PCB_BACK + tl) for x, y in m.TARGETS)])
    out["key"] = key()
    out["speaker-foam"] = foam()
    (x, y), (w, h, t) = m.SPEAKER, m.SPEAKER_SIZE
    out["speaker-dummy"] = block(x - w / 2, y - h / 2, x + w / 2, y + h / 2, 0, t)
    for dx in (-3.7, 3.7):     # the board's four slots under it
        for dy in (-4.4, 4.4):
            out["pcb-dummy"] -= block(x + dx - 0.8, y + dy - 1.2, x + dx + 0.8, y + dy + 1.2, Z_PCB_BACK, 0, r=0.79)
    (x0, y0, x1, y1, r), _ = lens_outline()
    out["lens-dummy"] = block(x0, y0, x1, y1, Z_GLASS, Z_TOP, r=r)
    out["tail-dummy"] = tail()
    return out


def plugs():
    """Plugs, as shapes to print in a soft material: one for the rear socket, its skin level with the rear face, six pegs in
    the socket's contacts and a notch for a finger nail; one for the lock point; one for the USB-C opening.
    Sizes are a first guess: nothing is printed or tried."""
    lock = cyl(0, 0, 8.0, 0, 0.8) + cyl(0, 0, 3.5, 0.8, 3.6)
    (px, py), (sw, sh, _), g = m.SOCKET_PLAY, m.SOCKET, 0.1
    w, h = sw + 2 * (px - g), sh + 2 * (py - g)
    socket = Rectangle(w, h) - Pos(0, h / 2) * Circle(1.2)
    socket = extrude(socket, amount=m.PLUG_SKIN)
    for i in (0, 5, 11):
        for y in (-1, 1):
            socket += Pos((i - 5.5) * m.SOCKET_PITCH, y * m.SOCKET_PITCH / 2, m.PLUG_SKIN) * extrude(Rectangle(0.8, 0.8), amount=2.5)
    # USB-C: a skin that fills the seat, a hollow stub in the mouth round the receptacle's tongue, a nail's notch at one end
    sw, sh = (v - 0.2 for v in m.USB_SEAT)
    usb = slot(0, 0, sw, sh, 0, m.PLUG_SKIN) + slot(0, 0, 8.2, 2.4, m.PLUG_SKIN, m.PLUG_SKIN + 2.5)
    usb -= slot(0, 0, 7.2, 1.2, m.PLUG_SKIN, m.PLUG_SKIN + 3) + cyl(sw / 2, 0, 1.6, -1, 1)
    return {"plug-lock": lock, "plug-usb": usb, "plug-socket": socket}


def placeholders():
    """The board's parts without a 3D model as boxes on the part side (ref -> solid), or {} before `pcb.py fab`."""
    if not PLACEHOLDERS.exists():
        return {}
    return {ref: Pos(x, -y, z / 2) * Rot(0, 0, rot) * Box(w, h, z)
            for ref, (x, y, rot, w, h, z) in json.loads(PLACEHOLDERS.read_text()).items()}


def overlap(a, b):
    """Volume shared by two shapes (mm3), solid by solid; pairs whose boxes do not meet are skipped."""
    total = 0.0
    for s in a.solids():
        p = s.bounding_box()
        for t in b.solids():
            q = t.bounding_box()
            if (p.min.X > q.max.X or q.min.X > p.max.X or p.min.Y > q.max.Y or q.min.Y > p.max.Y
                    or p.min.Z > q.max.Z or q.min.Z > p.max.Z):
                continue
            h = s & t
            total += h.volume if h else 0.0
    return total


def top_under(model, x0, y0, x1, y1):
    """Highest point of the board model over a rectangle of the PCB frame (or None), solid by solid."""
    top, prism = None, block(x0, y0, x1, y1, 0.01, 20)
    for t in model.solids():
        q = t.bounding_box()
        if q.max.X < x0 or q.min.X > x1 or q.max.Y < -y1 or q.min.Y > -y0 or q.max.Z < 0.01 or (top and q.max.Z <= top):
            continue
        cut = t & prism
        if cut and cut.volume > 1e-6:
            top = max(top or 0.0, cut.bounding_box().max.Z)
    return top


def walls():
    """Thinnest wall at the panel cavity's and the board cavity's corners against the round outline (mm)."""
    corners = [(OX0 + R_OUT, OY0 + R_OUT, CX0 + 0.5, CY0 + 0.5, 0.5), (OX1 - R_OUT, OY0 + R_OUT, CX1 - 0.5, CY0 + 0.5, 0.5),
               (OX0 + R_OUT, OY1 - R_OUT, -0.4 + m.PCB_R_BOTTOM + 0.2, CY1 - m.PCB_R_BOTTOM - 0.2,
                m.PCB_R_BOTTOM + 0.2)]
    return [R_OUT - math.hypot(cx - x, cy - y) - r for cx, cy, x, y, r in corners]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    part = body()
    parts = dummies()
    panel, tl = parts["panel-dummy"], parts["tail-dummy"]
    assert part.is_valid, "body"
    export_step(part, str(OUT / "maratus-core-body.step"))
    export_stl(part, str(OUT / "maratus-core-body.stl"), tolerance=0.02, angular_tolerance=0.2)
    bb = part.bounding_box()
    print(f"body: {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f} mm, volume {part.volume / 1000:.1f} cm3")
    ax, ay, aw, ah = m.PANEL_AA
    print(f"black border around the picture: {m.PANEL_X0 + ax - OX0 - RIM:.2f} mm sides, {PY0 + ay - OY0 - RIM:.2f} mm "
          f"top, {OY1 - RIM - (PY0 + ay + ah):.2f} mm bottom; rim {RIM} mm")
    print(f"panel edge to outline: {m.PANEL_X0 - OX0:.2f} mm sides, {PY0 - OY0:.2f} top, {OY1 - PY1:.2f} bottom "
          f"(at least {EDGE:.2f}); open band under the panel's bottom edge {CY1 - PCY1:.2f} mm")
    w = walls()
    print(f"thinnest walls: {min(w[:2]):.2f} mm at the panel cavity's top corners, {w[2]:.2f} mm at the board "
          f"cavity's bottom corners")
    mag = magnets()
    for name, other in (*parts.items(), ("magnets", mag)):
        v = overlap(part, other)
        print(f"  overlap body / {name}: {v:.2f} mm3")
        assert v < 0.01, f"body collides with {name}"
    v = overlap(tl, panel)
    print(f"  overlap tail / panel: {v:.2f} mm3")
    assert v < 0.01, "tail collides with the panel"
    air = max((chamber(m.CHAMBER_WALL, Z_PCB_BACK) - part).solids(), key=lambda s: s.volume).volume
    print(f"speaker chamber: {air / 1000:.2f} cm3 under the board (the data sheet measures in 1 cm3)")
    print(f"speaker: {Z_PANEL_BACK - m.FPC_T - m.SPEAKER_SIZE[2]:.2f} mm below the tail's wide part")
    for a, b in (("speaker-dummy", "tail-dummy"), ("speaker-dummy", "panel-dummy"), ("speaker-dummy", "targets-dummy"),
                 ("speaker-foam", "targets-dummy")):
        v = overlap(parts[a], parts[b])
        print(f"  overlap {a} / {b}: {v:.2f} mm3")
        assert v < 0.01, f"{a} collides with {b}"
    print(f"magnets: {len(m.DOCK_MAGNETS)} x {m.MAGNET_D:.0f} x {m.MAGNET_T:.0f} mm behind {MAGNET_SKIN} mm of floor, "
          f"{Z_PCB_BACK - mag.bounding_box().max.Z:.2f} mm under the PCB")
    labelled = []
    for name, shape in (("body", part), *parts.items()):
        shape.label = name
        labelled.append(shape)
    export_step(Compound(children=labelled, label="maratus-core"), str(OUT / "maratus-core-assembly.step"))
    for name, other in (*parts.items(), *plugs().items()):
        export_stl(other, str(OUT / f"{name}.stl"), tolerance=0.03)
    (OUT / "key-set").mkdir(exist_ok=True)   # trial keys, to take out the key's play (mech.KEY_SET)
    for h in m.KEY_SET:
        k = key(h, f"{h * 100:.0f}")
        assert k.is_valid and overlap(part, k) < 0.01, f"trial key {h}"
        export_stl(k, str(OUT / "key-set" / f"key-{h * 100:.0f}.stl"), tolerance=0.02)
    print(f"trial keys: {len(m.KEY_SET)} in key-set/, made for switches {m.KEY_SET[0]:.2f} to {m.KEY_SET[-1]:.2f} mm high")
    # for a laser cutter or a print shop: the lens's outline and its clear window, in millimetres
    dxf = ExportDXF(unit=Unit.MM)
    for layer, (x0, y0, x1, y1, r) in zip(("outline", "window"), lens_outline()):
        dxf.add_layer(layer)
        dxf.add_shape(Pos((x0 + x1) / 2, -(y0 + y1) / 2) * RectangleRounded(x1 - x0, y1 - y0, r), layer=layer)
    dxf.add_layer("mark")
    mx, my = mark_front()
    dxf.add_shape(Pos(mx, -my) * mark(), layer="mark")
    dxf.write(str(OUT / "maratus-core-lens.dxf"))
    (x0, y0, x1, y1, r), _ = lens_outline()
    print(f"lens: {x1 - x0:.2f} x {y1 - y0:.2f} x {LENS_T} mm, corners {r:.1f} mm -> maratus-core-lens.dxf")
    board = BASE / "maratus-core-pcb.step"      # written by `tools/pcb.py fab`: the routed board with its 3D models
    if not board.exists():
        return
    pcb3d = Pos(0, 0, -m.PCB_T) * import_step(str(board))   # KiCad's STEP frame: y flipped, z = 0 on the board's back
    bb = pcb3d.bounding_box()
    if abs(bb.size.X - m.PCB_W) > 0.5 or abs(bb.size.Y - m.USB_MOUTH) > 0.3:
        print(f"  board model is {bb.size.X:.1f} x {bb.size.Y:.1f} mm, not this layout's board: run tools/pcb.py fab")
        return
    boxes = placeholders()
    model = Compound(children=[*pcb3d.solids(), *boxes.values()])
    bb = model.bounding_box()
    print(f"board model ({len(boxes)} parts without a model as boxes: {', '.join(boxes)}): parts reach {bb.max.Z:.2f} mm "
          f"in front of the PCB ({Z_PANEL_BACK - bb.max.Z:.2f} mm below the panel) and {Z_PCB_BACK - bb.min.Z:.2f} mm "
          f"behind it ({bb.min.Z - Z_FLOOR:.2f} mm above the floor)")
    for name, a in (("body", part), ("panel", panel), ("magnets", mag), ("tail", tl), ("key", parts["key"]),
                    ("targets", parts["targets-dummy"]), ("speaker foam", parts["speaker-foam"])):
        v = overlap(a, model)
        print(f"  overlap {name} / board model: {v:.2f} mm3")
        assert v < 0.05, f"{name} collides with the board model"
    # what lies under the folded tail, against the tail's underside on the panel's back
    x0, (wc, ww, wl), under = m.PANEL_X0, m.TAIL_WIDE, Z_PANEL_BACK - m.FPC_T
    jx0, jx1, jy0, jy1 = m.TAIL_JOINT
    for what, rect in (("its wide part", (x0 + wc - ww / 2, PY1 - wl, x0 + wc + ww / 2, PY1)),
                       ("the backlight lead's joint", (x0 + jx0, PY1 - jy1, x0 + jx1, PY1 - jy0)),
                       ("the first run up to the fold", (m.LCD_TAIL_X - m.LCD_TAIL_W / 2, m.TAIL_FOLD_Y,
                                                         m.LCD_TAIL_X + m.LCD_TAIL_W / 2, PY1 - wl))):
        z = top_under(model, *rect)
        print(f"  under the tail, {what}: " + (f"parts reach {z:.2f} mm, {under - z:.2f} mm below the tail"
                                                 if z is not None else "no parts"))


if __name__ == "__main__":
    main()
