#!/usr/bin/env python3
"""Maratus Dock: what tools/dock_print.py takes from here (magnet pockets, box helpers, the base board's thickness) and
the picture on the display in the renders.

  out/tools/cadenv/bin/python tools/dock.py     -> out/dock-screen.png (read by tools/dock_blend.py)

Dock frame: x right (seen from the customer's side), y towards the back, z up, table at z = 0.
"""
import pathlib
import sys

from build123d import Box, Circle, Pos, extrude

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mech as m  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent / "mechanical"
BIG = 400.0
PLUG_THT = 8.0                               # mated height of a PH plug on its THT header (jst_ePH.pdf p.1)
MAG_POCKET = 2 * m.MAGNET_T + 0.1            # a stack of two discs, 0.1 mm under the Dock's front face
BASE = dict(t=1.6)                           # the base board
SHELF_H = 3.5                                # its height over the plate: the jack's pins are 3.05 mm long (wurth_7499010121A.pdf p.1)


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
