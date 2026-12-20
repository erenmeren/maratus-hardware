#!/usr/bin/env python3
"""Sheet for the owner: the Core's rear contacts, 20 single parts, each in its own hole (design-spec section 7).

  out/tools/cadenv/bin/python tools/rear_contacts_sheet.py [OUT.pdf]
      default ~/Documents/maratus/design/maratus-core-rear-contacts.pdf; needs rsvg-convert. Working files in
      out/rear-contacts/.

Page 1: the rear at 1 : 1 with the 20 Mill-Max 1942-0-00-15-00-00-03-0 flat targets, the lock hole and the key.
Page 2: a section through one target with a Dock's spring pin on it, and what to buy. Drawings from tools/mech.py
and the figures below, not pictures of the generated body.
"""
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import enclosure as e  # noqa: E402
import mech as m  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.home() / "Documents/maratus/design/maratus-core-rear-contacts.pdf"
WORK = ROOT / "out" / "rear-contacts"

# Mill-Max 1942-0-00-15-00-00-03-0, docs/reference/millmax_1942-0-00-15-00-00-03-0.pdf p.1-2: face (flange) 1.78 mm,
# 0.76 mm high; knurl 1.47 mm, 0.79 mm long; body 1.35 mm; face to the end of the body 4.19 mm; tail 0.51 mm, 7.37 mm in
# all. Soldered into the board (alternate mounting, 0.61 mm hole), the end of its body on the board's back.
FACE_D, FACE_H, KNURL_D, KNURL_L, BODY_D, BODY_L, TAIL_D, ALL_L = 1.78, 0.76, 1.47, 0.79, 1.35, 4.19, 0.51, 7.37
HOLE = 2.10                                       # its hole in the floor: 0.16 mm play all round
PITCH, ROWS = 3.0, 3.0                            # 2 x 10 at 3.0 mm, rows 3.0 mm apart
RECESS = 0.10                                     # face behind the rear face, as the key's
STANDOFF = BODY_L + RECESS - 1.6                  # board back to the floor: 2.69
TARGETS = [(m.REAR_PADS[0] + (i - 4.5) * PITCH, m.REAR_PADS[1] + dy) for dy in (-ROWS / 2, ROWS / 2) for i in range(10)]
KEY = m.USER_KEY
KEY_D, HOLE_D = 11.0, 11.4                        # the key and its hole in the floor
EDGE_ROUND = 2.5                                  # the rear edge's round (tools/enclosure.py, body())
BODY, FACE, EDGE_C, INK, GREY = "#c9c9ce", "#e4e4e8", "#9a9aa0", "#1d1d1f", "#6e6e73"
KEY_C, WINDOW, GOLD = "#f2f2f5", "#3a3a3c", "#c9a54b"


class Rear:
    """The rear seen from the back: sheet x mirrors PCB x."""

    def __init__(self, x0, y0, s):
        self.x0, self.y0, self.s = x0, y0, s

    def p(self, x, y):
        return self.x0 + (e.OX1 - x) * self.s, self.y0 + (y - e.OY0) * self.s

    def rrect(self, x0, y0, x1, y1, r, style):
        (a, b), (c, d) = self.p(x1, y0), self.p(x0, y1)
        return f'<rect x="{a:.3f}" y="{b:.3f}" width="{c - a:.3f}" height="{d - b:.3f}" rx="{r * self.s:.3f}" {style}/>'

    def circle(self, x, y, dia, style):
        cx, cy = self.p(x, y)
        return f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{dia / 2 * self.s:.3f}" {style}/>'

    def draw(self):
        """The rear with the single contacts, the lock hole and the key."""
        out = [self.rrect(e.OX0, e.OY0, e.OX1, e.OY1, e.R_OUT, f'fill="{BODY}" stroke="{EDGE_C}" stroke-width="0.25"'),
               self.rrect(e.OX0 + EDGE_ROUND, e.OY0 + EDGE_ROUND, e.OX1 - EDGE_ROUND, e.OY1 - EDGE_ROUND,
                          e.R_OUT - EDGE_ROUND, f'fill="{FACE}"')]
        for x, y in TARGETS:
            out.append(self.circle(x, y, HOLE, f'fill="{WINDOW}"'))
            out.append(self.circle(x, y, FACE_D, f'fill="{GOLD}"'))
        for x, y in m.DOCK_LOCK:
            out.append(self.circle(x, y, 4.5, f'fill="{WINDOW}"'))
            out.append(self.circle(x, y, 3.4, f'fill="none" stroke="#8e8e93" stroke-width="{0.35 * self.s:.3f}"'))
        out.append(self.circle(*KEY, HOLE_D, 'fill="#a1a1a6"'))
        out.append(self.circle(*KEY, KEY_D, f'fill="{KEY_C}" stroke="#d1d1d6" stroke-width="{0.15 * self.s:.3f}"'))
        return "".join(out)


def text(x, y, t, size=3.2, weight=300, fill=INK, anchor="start"):
    t = t.replace("&", "&amp;").replace("<", "&lt;")
    return (f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{t}</text>')


def lines(x, y, rows, size=3.0, lead=1.45, **kw):
    return "".join(text(x, y + i * size * lead, r, size, **kw) for i, r in enumerate(rows))


def page(content, w=297, h=210):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}" '
            f'font-family="Noto Sans, DejaVu Sans, sans-serif"><rect width="{w}" height="{h}" fill="#ffffff"/>'
            f'{content}</svg>')


def page_rear():
    out = [text(20, 17, "Rear contacts: one by one, each in its own hole", 7, 500),
           text(20, 24.5, "The Core seen from the back, 1 : 1 (print at 100 %: the bar is 50 mm).", 3.2, 300, GREY)]
    a = Rear(20, 40, 1.0)
    out.append(a.draw())
    out.append(lines(125, 50, [
        "20 gold contacts, each in its own 2.1 mm hole, 2 rows of 10, 3 mm apart.",
        "Their faces are 0.10 mm behind the rear face: flush to the eye and the finger.",
        "The key at the top right (the top left seen from the front), the lock hole in the middle."], 2.9, fill=GREY))
    bl = a.p(e.OX1, e.OY1)
    out.append(f'<line x1="{bl[0]:.2f}" y1="{bl[1] + 12:.2f}" x2="{bl[0] + 50:.2f}" y2="{bl[1] + 12:.2f}" '
               f'stroke="{INK}" stroke-width="0.4"/>')
    out.append(text(bl[0] + 52, bl[1] + 13, "50 mm", 2.8, 300, GREY))
    return page("".join(out))


def page_section():
    s = 9.0
    out = [text(20, 17, "Section through one contact", 7, 500),
           text(20, 24.5, "9 : 1. The Core above, a Dock's spring pin below it, pressed in as when the Core sits on the Dock.",
                  3.2, 300, GREY)]
    x0, zb = 112, 120                                                  # sheet x of the axis, sheet y of the rear face
    z_floor, z_back = 1.6, 1.6 + STANDOFF                               # heights above the rear face
    Z = lambda z: zb - z * s                                           # noqa: E731
    X = lambda x: x0 + x * s                                           # noqa: E731

    def box(xa, xb, za, zb_, colour, stroke=False):
        st = ' stroke="#8e8e93" stroke-width="0.2"' if stroke else ""
        return (f'<rect x="{X(min(xa, xb)):.2f}" y="{Z(max(za, zb_)):.2f}" width="{abs(xb - xa) * s:.2f}" '
                f'height="{abs(zb_ - za) * s:.2f}" fill="{colour}"{st}/>')
    half = 6.0
    face = RECESS
    out += [box(-half, -HOLE / 2, 0, z_floor, BODY), box(HOLE / 2, half, 0, z_floor, BODY),     # floor
            box(-half, half, z_back, z_back + m.PCB_T, "#3f7d4f"),                                  # board
            box(-FACE_D / 2, FACE_D / 2, face, face + FACE_H, GOLD),                              # target
            box(-KNURL_D / 2, KNURL_D / 2, face + FACE_H, face + FACE_H + KNURL_L, GOLD),
            box(-BODY_D / 2, BODY_D / 2, face + FACE_H + KNURL_L, face + BODY_L, GOLD),
            box(-TAIL_D / 2, TAIL_D / 2, face + BODY_L, face + ALL_L, GOLD),
            box(-0.9, -TAIL_D / 2, z_back + m.PCB_T, z_back + m.PCB_T + 0.35, "#b0b0b5"),           # solder
            box(TAIL_D / 2, 0.9, z_back + m.PCB_T, z_back + m.PCB_T + 0.35, "#b0b0b5"),
            # the Dock below: its face on the Core's rear face, a spring pin (0.9 mm plunger, 1.5 mm body) pressing in
            box(-half, half, -3.5, 0, "#f2a23a"), box(-0.45, 0.45, face, -1.2, "#d9d9de", True),
            box(-0.75, 0.75, -1.2, -3.5, "#c7c7cc", True)]
    lx = X(half) + 10

    def label(x, z, t, ty=None):
        ty = Z(z) if ty is None else ty
        return (f'<polyline points="{X(x):.2f},{Z(z):.2f} {lx - 7:.2f},{Z(z):.2f} {lx - 2:.2f},{ty:.2f}" fill="none" '
                f'stroke="{GREY}" stroke-width="0.2"/>' + text(lx, ty + 1.1, t, 3.0, 300, INK))
    out += [label(0.3, face + ALL_L - 0.6, "its tail, soldered on the board's other side", Z(face + ALL_L) - 4),
            label(half - 0.5, z_back + 0.6, "board, 1.2 mm, 2.69 mm above the floor"),
            label(BODY_D / 2, face + BODY_L - 1.2, "contact Mill-Max 1942, gold, standing on the board", Z(z_back) + 8),
            label(half - 0.5, 0.8, "floor of the body, 1.6 mm, a 2.1 mm hole for each contact"),
            label(FACE_D / 2, face + 0.2, "its face, 1.78 mm, 0.10 mm behind the rear face", Z(0) + 5),
            label(half - 0.5, -2.0, "a Dock: its spring pins press the faces", Z(-2.0) + 4)]
    out.append(f'<line x1="{X(-half - 5):.2f}" y1="{Z(0):.2f}" x2="{X(half):.2f}" y2="{Z(0):.2f}" stroke="{INK}" '
               'stroke-width="0.25" stroke-dasharray="2 1"/>')
    out.append(text(X(-half - 5), Z(0) - 2, "rear face", 3.0, 300, GREY))
    out.append(lines(20, 160, [
        "What to buy for the Core: Mill-Max 1942-0-00-15-00-00-03-0, 20 for each Core (Mouser UK and Digi-Key UK; about",
        "GBP 0.22 each at Mouser UK on 2026-12-12). 25 for the test print.",
        "For the Dock: the spring pin BAT WIRELESS BWCD-L5.0W2.0H2.5 (LCSC C2826549), 25 for the test print",
        "(tools/contact_test_print.py: core-plate, guide-plate, dock-block-BW).",
        "The board holds them: a fifth screw left of the contacts takes part of the Dock's push (inside, not seen).",
    ], 3.0, fill=GREY))
    return page("".join(out))


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    print(f"standoff {STANDOFF:.2f} mm; contact field {min(x for x, _ in TARGETS):.1f}..{max(x for x, _ in TARGETS):.1f} x "
          f"{min(y for _, y in TARGETS):.1f}..{max(y for _, y in TARGETS):.1f} (PCB frame)")
    pdfs = []
    for n, svg in enumerate((page_rear(), page_section()), 1):
        f = WORK / f"page{n}.svg"
        f.write_text(svg)
        pdf = WORK / f"page{n}.pdf"
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(pdf), str(f)], check=True)
        pdfs.append(str(pdf))
    subprocess.run(["pdfunite", *pdfs, str(OUT)], check=True)
    print(OUT)


if __name__ == "__main__":
    main()
