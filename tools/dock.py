#!/usr/bin/env python3
"""Maratus Dock: the parts tools/dock_print.py takes from here (the port drawer with its base board, the magnet
pockets, box helpers) and the picture on the display in the renders.

  out/tools/cadenv/bin/python tools/dock.py     -> out/dock-screen.png (read by tools/dock_blend.py)

Until 2026-12-13 this file also drew the two Dock bodies of 2026-11-10, BAR and FLOAT, with a saddle for a vertical
pad field (stopped since 2026-11-14). The owner chose D TILE on 2026-12-13 (tools/dock_print.py) and dropped the
other looks; the old code is in git history and in out/archive/2026-12-13-dropped-docks.tar.gz.

Dock frame: x right (seen from the customer's side), y towards the back, z up, table at z = 0.
RJ45: Wurth 7499010121A, docs/reference/wurth_7499010121A.pdf p.1. Harness plugs: docs/reference/jst_ePH.pdf.
Not a tooling design: no draft angles, screw strength not analysed, nothing printed or tested.
"""
import pathlib
import sys

from build123d import Box, Circle, Cone, Pos, RectangleRounded, Rot, extrude

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import enclosure as core  # noqa: E402
import mech as m  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent / "mechanical"
BIG = 400.0
PLUG_THT = 8.0                               # mated height of a PH plug on its THT header (jst_ePH.pdf p.1)
MAG_POCKET = 2 * m.MAGNET_T + 0.1            # a stack of two discs, 0.1 mm under the Dock's front face
# Base board (KiCad x, y; Dock x = 23.1 - x, y from the front edge to the rear edge on the port panel's inside):
# 46.2 x 25 mm, parts up. The jack has no 3D model on this machine: a box from its footprint's F.Fab outline and its
# height (wurth_7499010121A.pdf p.1: 16.1 x 25.4 x 13.55 mm); it stands 2.3 mm over the rear edge. j3 = harness header.
BASE = dict(size=(46.2, 25.0), t=1.6, holes=[(3.0, 12.0), (17.0, 21.0)], rj45_x=37.05, usb_x=6.6,
            jack=(29.0, 1.9, 45.1, 27.3, 13.55), j3=(22.2, 4.55, 27.7, 23.45))
# Port panel: width, height, thickness. 1.3 mm since 2026-11-21 (was 2.0): the USB-C opening is the Core's small oval
# with no pocket for the plug's overmould (owner), so the receptacle's mouth, at the panel's inside, has to lie within
# 1.85 mm of the outer face (as in tools/enclosure.py); the jack is now 1.0 mm proud of the panel.
PANEL = (49.2, 20.0, 1.3)
SHELF_H = 3.5                                # under the board: the jack's pins are 3.05 mm long (wurth p.1)
RJ45_CUT = (16.6, 14.05)                     # panel cut-out of the jack, from the base board's top face
# Shelf under the base board (KiCad x0, y0, x1; to the rear edge): not under the jack's pins and pegs, not under the
# front edge's notch. Pockets (x0, y0, x1, y1, depth) for the USB-C shell's legs and the harness header's pins.
SHELF = [(0.3, 9.0, 5.5), (5.5, 14.2, 28.6), (28.6, 18.5, 45.9)]
SHELF_POCKETS = [(1.2, 16.6, 12.0, 23.6, 1.5), (23.2, 14.2, 25.6, 22.4, 2.6)]
DRAWER_SCREWS = [(14.5, 16.0), (37.0, 21.75)]    # from below into the shelf (KiCad x, y)


def box(u0, v0, w0, u1, v1, w1):
    return Pos((u0 + u1) / 2, (v0 + v1) / 2, (w0 + w1) / 2) * Box(u1 - u0, v1 - v0, w1 - w0)


def above(z):
    """Everything at Dock height z or higher."""
    return Pos(0, 0, z + BIG / 2) * Box(BIG, BIG, BIG)


def magnets(f, places, skin=0.0):
    """The Dock's magnets: (solid to add inside the Dock's outer shape, cutter, the two stacks). With skin = 0 each
    pocket is open to the front, where the magnets are glued in, and has 1.2 mm of plastic around and behind it.
    With skin > 0 the front stays closed (`skin` of plastic in front of the magnets, as in the Core's floor) and the
    pocket opens backwards into the Dock's inside, from where the magnets are glued in."""
    def discs(radius, w0, w1):
        each = [Pos(u, v, w0) * extrude(Circle(radius), amount=w1 - w0) for u, v in places]
        return f.place(sum(each[1:], each[0]))
    r = m.MAGNET_D / 2
    if skin:
        return (discs(r + 1.3, -skin - MAG_POCKET, 0), discs(r + 0.1, -skin - MAG_POCKET - 6.0, -skin),
                discs(r, -skin - MAG_POCKET + 0.1, -skin))
    return discs(r + 1.3, -MAG_POCKET - 1.2, 0), discs(r + 0.1, -MAG_POCKET, 1), discs(r, -MAG_POCKET, -0.1)


def block(x0, y0, z0, x1, y1, z1):
    """Box in the Dock frame."""
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


class Drawer:
    """Port panel with the shelf that carries the base board. yp = y of the panel's outer face, zb = its bottom."""

    def __init__(self, yp, zb):
        self.yp, self.zb = yp, zb
        self.top = zb + SHELF_H + BASE["t"]         # the base board's top face

    def xy(self, x, y):
        """Base board (KiCad x, y) -> Dock (x, y)."""
        return BASE["size"][0] / 2 - x, self.yp - PANEL[2] - BASE["size"][1] + y

    def part(self):
        (pw, ph, pt), yp, zb, top = PANEL, self.yp, self.zb, self.top
        part = block(-pw / 2, yp - pt, zb, pw / 2, yp, zb + ph)
        jx, ux = self.xy(BASE["rj45_x"], 0)[0], self.xy(BASE["usb_x"], 0)[0]
        part -= block(jx - RJ45_CUT[0] / 2, yp - pt - 1, top, jx + RJ45_CUT[0] / 2, yp + 1, top + RJ45_CUT[1])
        # USB-C opening: the Core's oval (tools/enclosure.py), no pocket for the plug's overmould (owner, 2026-11-21)
        part -= Pos(ux, yp - pt / 2, top + 1.63) * Rot(90, 0, 0) * extrude(
            RectangleRounded(core.USB_W, core.USB_H, core.USB_H / 2 - 0.01), amount=pt / 2 + 1, both=True)
        for x0, y0, x1 in SHELF:
            (ax, ay), (bx, by) = self.xy(x0, y0), self.xy(x1, BASE["size"][1])
            part += block(bx, ay, zb, ax, by + 0.01, zb + SHELF_H)
        for x0, y0, x1, y1, depth in SHELF_POCKETS:
            (ax, ay), (bx, by) = self.xy(x0, y0), self.xy(x1, y1)
            part -= block(bx, ay, zb + SHELF_H - depth, ax, by, zb + SHELF_H + 1)
        for xy in BASE["holes"]:            # M2 pilot holes for the board's screws
            part -= Pos(*self.xy(*xy), zb + 0.2) * extrude(Circle(0.85), amount=SHELF_H)
        for xy in DRAWER_SCREWS:            # and for the screws from below
            part -= Pos(*self.xy(*xy), zb) * extrude(Circle(0.85), amount=3.2)
        return part

    def opening(self, depth, up=0.2):
        """Cutter for the Dock's rear: the way in for the drawer (the board has 0.5 mm play each side), and a 1 mm
        ledge at each end of the panel (0.2 mm play around it). `up`: how far the cut goes above the panel."""
        (pw, ph, pt), yp, zb = PANEL, self.yp, self.zb
        return (block(-pw / 2 + 1.0, yp - depth, zb - 0.2, pw / 2 - 1.0, yp + 5, zb + ph + up)
                + block(-pw / 2 - 0.2, yp - pt - 0.05, zb - 0.2, pw / 2 + 0.2, yp + 5, zb + ph + up))

    def screw(self, i, length):
        """Cutter for a countersunk M2 screw from below (head at z = 0) into the shelf's pilot hole i."""
        x, y = self.xy(*DRAWER_SCREWS[i])
        return Pos(x, y, 0) * extrude(Circle(1.15), amount=length) + Pos(x, y, 0.6) * Cone(1.95, 0.75, 1.2)


def screen_image(path, px=1024):
    """What the display shows in the pictures: the text of the concept picture on maratus.co and a QR code, on black.
    The lit area is not centred on the glass (2.95 mm above it, 8.71 mm below), so the layout is placed from the
    glass's centre. Firmware has to do the same, or the content sits 2.9 mm too high."""
    import subprocess
    from PIL import Image, ImageDraw, ImageFont
    _, ay, aw, ah = m.PANEL_AA
    k = px / aw                                                     # pixels per mm
    row = lambda mm: round((m.PANEL_H / 2 + mm - ay) * k)           # mm below the glass's centre -> image row
    qr = path.with_name("dock-qr.png")                              # 25 modules of 20 px: 35 mm
    subprocess.run(["qrencode", "-o", str(qr), "-s", "20", "-m", "0", "-l", "M", "https://maratus.co"], check=True)
    code = Image.open(qr).convert("L").point(lambda p: 255 - p)
    img = Image.new("RGB", (px, round(ah * k)), (0, 0, 0))
    img.paste(Image.merge("RGB", (code, code, code)), ((px - code.width) // 2, row(-16.0)))
    font = lambda style, size: ImageFont.truetype(subprocess.run(
        ["fc-match", "-f", "%{file}", f"Noto Sans:{style}"], capture_output=True, text=True, check=True).stdout, size)
    draw = ImageDraw.Draw(img)
    for text, fnt, mm in (("A little surprise.", font("bold:italic", 80), -25.9), ("Just for you.", font("regular", 44), 24.1)):
        draw.text(((px - draw.textlength(text, font=fnt)) / 2, row(mm)), text, font=fnt, fill=(226, 245, 106))
    img.save(path)


if __name__ == "__main__":
    screen_image(ROOT.parent / "out" / "dock-screen.png")
