#!/usr/bin/env python3
"""Sheet for the owner: where the rear user key can go on the Core's back, and the options as views (design-spec
section 9, User button, 2026-12-12).

  out/tools/cadenv/bin/python tools/rear_key_sheet.py [OUT.pdf]
      default ~/Documents/maratus/design/maratus-core-rear-key.pdf; needs rsvg-convert. Working files in out/rear-key/.

Page 1: the rear face seen from the back at 1 : 1, the parts inside dashed, and a map of the key centre's possible
places: room for the 11 mm key and its 13.4 mm flange in the floor, the switch (C&K KMR231G, 5.0 x 2.6 mm layout) on
the board's back, and how far the board bends under the switch at 3 N with today's four screws.
Page 2: the options as plain views. Page 3: a section through the key.
Dimensions come from tools/mech.py and tools/enclosure.py (hence the cadenv Python).

The bending is a Kirchhoff plate of bare FR4 (E 18 GPa, the low end), free edges, each screw head clamping a 3.8 mm
disc of the board (w = 0 at its centre and on its rim), solved by Rayleigh-Ritz on Legendre products. Checked against
the beam formula for a narrow strip within 2 % (2026-12-12). Parts and the module's shield stiffen the real board.
"""
import datetime
import math
import pathlib
import subprocess
import sys

import numpy as np
from numpy.polynomial import legendre as leg

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import enclosure as e  # noqa: E402
import mech as m  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.home() / "Documents/maratus/design/maratus-core-rear-key.pdf"
WORK = ROOT / "out" / "rear-key"

KEY_D, HOLE_D, FLANGE_D = 11.0, 11.4, 13.4       # key, its hole in the floor, the flange behind the floor
SW_PADS = (5.0, 2.6)                              # KMR2 G layout (ck_kmr2.pdf p.2)
FORCE, LIMIT = 3.0, 0.025                         # N (KMR231G), mm of board bending that still counts as firm
EDGE_ROUND = 2.5                                  # the rear edge's round (tools/enclosure.py, body())
DOCK_Y = 45.0                                     # below this (PCB y) a Dock lies against the rear: approximate
OPTIONS = {                                       # letter: key centres (PCB frame), screws if not today's
    "A": [(62.0, 8.0)],
    "B": [(12.0, 8.0)],
    "C": [(62.0, 8.0), (12.0, 8.0)],
    "D": [(37.0, 11.0)],
    "E": [(65.5, 2.0)],
}
# The board and the rear as they were when the owner chose from this sheet (2026-12-12, before the P1 round): four
# corner screws and Promax's 2 x 10 housing in its window (tools/mech.py has the new ones since).
HOLES_0 = [(3.5, 3.5), (m.PCB_W - 3.5, 3.5), (3.5, m.PCB_H - 3.5), (m.PCB_W - 3.5, m.PCB_H - 3.5)]
CONTACT_BASE, CONTACT_BOSS = (50.4, 7.4, 2.5), (38.0, 5.5, 2.0)
E_HOLES = [h if h != (m.PCB_W - 3.5, 3.5) else (m.PCB_W - 3.5, 10.5) for h in HOLES_0]   # E: H2 7 mm lower

BODY, FACE, EDGE_C, INK, GREY = "#c9c9ce", "#e4e4e8", "#9a9aa0", "#1d1d1f", "#6e6e73"
KEY_C, WINDOW, BOSS_C, GOLD = "#f2f2f5", "#3a3a3c", "#2c2c2e", "#c9a54b"
OK_C, FIFTH_C = "#34c759", "#ff9f0a"


# ---------------------------------------------------------------- plate
def plate(holes, pts, E=18000.0, nu=0.15, N=18):
    """Bending (mm) under FORCE at each point of pts (k x 2, PCB frame), the load at that same point."""
    a, b = m.PCB_W / 2, m.PCB_H / 2
    D = E * m.PCB_T ** 3 / (12 * (1 - nu ** 2))
    idx = [(i, j) for i in range(N) for j in range(N) if i + j < N + 2]
    g, wq = leg.leggauss(40)
    V = leg.legvander(g, N - 1).T                                         # (N, q)
    d1 = np.array([leg.legval(g, leg.legder(np.eye(N)[i])) for i in range(N)])
    d2 = np.array([leg.legval(g, leg.legder(np.eye(N)[i], 2)) for i in range(N)])

    def gram(A, B):
        return (A * wq) @ B.T

    G = {k: gram(*v) for k, v in {"VV": (V, V), "22": (d2, d2), "2V": (d2, V), "11": (d1, d1)}.items()}
    sx, sy = 1 / a, 1 / b
    ii = np.array([p[0] for p in idx]); jj = np.array([p[1] for p in idx])
    K = (G["22"][np.ix_(ii, ii)] * G["VV"][np.ix_(jj, jj)] * sx ** 4
         + G["VV"][np.ix_(ii, ii)] * G["22"][np.ix_(jj, jj)] * sy ** 4
         + nu * (G["2V"][np.ix_(ii, ii)] * G["2V"][np.ix_(jj, jj)].T
                 + G["2V"][np.ix_(ii, ii)].T * G["2V"][np.ix_(jj, jj)]) * sx ** 2 * sy ** 2
         + 2 * (1 - nu) * G["11"][np.ix_(ii, ii)] * G["11"][np.ix_(jj, jj)] * sx ** 2 * sy ** 2) * D * a * b

    def phi(p):
        p = np.atleast_2d(p)
        X = leg.legvander((p[:, 0] - a) / a, N - 1); Y = leg.legvander((p[:, 1] - b) / b, N - 1)
        return X[:, ii] * Y[:, jj]                                        # (k, n)

    sup = [(x + r * math.cos(t), y + r * math.sin(t)) for x, y in holes
           for r, t in [(0, 0)] + [(1.9, 2 * math.pi * k / 8) for k in range(8)]]
    C = phi(np.array(sup))
    n, c = len(idx), len(sup)
    A = np.block([[K, C.T], [C, np.zeros((c, c))]])
    P = phi(pts)
    Z = np.linalg.pinv(A) @ np.vstack([P.T, np.zeros((c, len(P)))])
    return FORCE * np.sum(P.T * Z[:n], axis=0)


# ---------------------------------------------------------------- where the key fits
def seg_dist(px, py, x0, y0, x1, y1):
    t = np.clip(((px - x0) * (x1 - x0) + (py - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2 or 1), 0, 1)
    return np.hypot(px - x0 - t * (x1 - x0), py - y0 - t * (y1 - y0))


def rect_dist(px, py, x0, y0, x1, y1):
    return np.hypot(np.maximum(np.maximum(x0 - px, px - x1), 0), np.maximum(np.maximum(y0 - py, py - y1), 0))


def rrect_inside(px, py, x0, y0, x1, y1, r):
    """True where (px, py) is inside the rounded rectangle."""
    cx = np.clip(px, x0 + r, x1 - r); cy = np.clip(py, y0 + r, y1 - r)
    return (px >= x0) & (px <= x1) & (py >= y0) & (py <= y1) & (np.hypot(px - cx, py - cy) <= r)


def fits(px, py, holes=HOLES_0):
    """True where a key centred at (px, py) has room. Reasons in the comments."""
    fr = FLANGE_D / 2
    inset = EDGE_ROUND + KEY_D / 2 + 1.5                               # key 1.5 mm inside the rear edge's round
    ok = rrect_inside(px, py, e.OX0 + inset, e.OY0 + inset, e.OX1 - inset, e.OY1 - inset, max(e.R_OUT - inset, 0.1))
    ok &= (px >= SW_PADS[0] / 2 + 0.5) & (px <= m.PCB_W - SW_PADS[0] / 2 - 0.5)     # switch on the board
    ok &= (py >= SW_PADS[1] / 2 + 0.5) & (py <= m.PCB_H - SW_PADS[1] / 2 - 0.5)
    for x, y in holes:                                                    # screw posts, 5.5 mm
        ok &= np.hypot(px - x, py - y) >= fr + 2.75
    for x, y in m.DOCK_LOCK:                                              # the nut's post, 10 mm
        ok &= np.hypot(px - x, py - y) >= fr + 5.0
    for x, y in m.DOCK_MAGNETS:                                           # magnet collars, 12.2 mm
        ok &= np.hypot(px - x, py - y) >= fr + (m.MAGNET_D + 2.2) / 2
    ax, ay, al, aw = m.ANTENNA                                            # its recess, 0.5 mm round it
    ok &= rect_dist(px, py, ax - al / 2 - 0.5, ay - aw / 2 - 0.5, ax + al / 2 + 0.5, ay + aw / 2 + 0.5) >= fr + 0.3
    (bl, bw, _), (cx, cy) = CONTACT_BASE, m.REAR_PADS                   # the contact part's pocket, a slot
    half = (bl + 0.4 - bw - 0.4) / 2
    ok &= seg_dist(px, py, cx - half, cy, cx + half, cy) - (bw + 0.4) / 2 >= fr + 0.5
    return ok


# ---------------------------------------------------------------- drawing
class View:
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

    def body(self, keys=()):
        s = self.s
        out = [self.rrect(e.OX0, e.OY0, e.OX1, e.OY1, e.R_OUT, f'fill="{BODY}" stroke="{EDGE_C}" stroke-width="0.25"'),
               self.rrect(e.OX0 + EDGE_ROUND, e.OY0 + EDGE_ROUND, e.OX1 - EDGE_ROUND, e.OY1 - EDGE_ROUND,
                          e.R_OUT - EDGE_ROUND, f'fill="{FACE}"')]
        (rl, rw, _), (px, py) = CONTACT_BOSS, m.REAR_PADS
        out.append(self.rrect(px - rl / 2 - 0.15, py - rw / 2 - 0.15, px + rl / 2 + 0.15, py + rw / 2 + 0.15, 0.3,
                              f'fill="{WINDOW}"'))
        out.append(self.rrect(px - rl / 2, py - rw / 2, px + rl / 2, py + rw / 2, 0.3, f'fill="{BOSS_C}"'))
        for i in range(10):                                               # 2 x 10 at 3.00 mm, rows 2.40 mm (sketch)
            for dy in (-1.2, 1.2):
                out.append(self.circle(px + (i - 4.5) * 3.0, py + dy, 1.0, f'fill="{GOLD}"'))
        for x, y in m.DOCK_LOCK:
            out.append(self.circle(x, y, 4.5, f'fill="{WINDOW}"'))
            out.append(self.circle(x, y, 3.4, f'fill="none" stroke="#8e8e93" stroke-width="{0.35 * s:.3f}"'))
        for x, y in keys:
            out.append(self.circle(x, y, HOLE_D, f'fill="#a1a1a6"'))
            out.append(self.circle(x, y, KEY_D, f'fill="{KEY_C}" stroke="#d1d1d6" stroke-width="{0.15 * s:.3f}"'))
        return "".join(out)

    def hidden(self):
        """The parts inside, dashed."""
        out = []
        (px, py) = m.REAR_PADS
        dash = f'fill="none" stroke="{GREY}" stroke-width="0.18" stroke-dasharray="1.2 0.8"'
        out.append(self.rrect(0, 0, m.PCB_W, m.PCB_H, m.PCB_R, dash))
        ax, ay, al, aw = m.ANTENNA
        out.append(self.rrect(ax - al / 2, ay - aw / 2, ax + al / 2, ay + aw / 2, 0.5, dash))
        for x, y in HOLES_0:
            out.append(self.circle(x, y, 5.5, dash))
        for x, y in m.DOCK_LOCK:
            out.append(self.circle(x, y, 10.0, dash))
        for x, y in m.DOCK_MAGNETS:
            out.append(self.circle(x, y, m.MAGNET_D, dash))
        (bl, bw, _) = CONTACT_BASE
        out.append(self.rrect(px - bl / 2, py - bw / 2, px + bl / 2, py + bw / 2, bw / 2, dash))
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


def edges(x, y):
    """Distances (mm) of a key centre from the body's side and top edges, seen from the back."""
    return min(e.OX1 - x, x - e.OX0), y - e.OY0


# ---------------------------------------------------------------- pages
def page_map(stiff):
    v = View(22, 38, 1.0)
    out = [text(22, 17, "Rear key: where it can go", 7, 500),
           text(22, 24.5, "Maratus Core, the rear face seen from the back, 1 : 1 (print at 100 %: the bar is 50 mm). "
                f"{datetime.date.today():%Y-%m-%d}", 3.2, 300, GREY)]
    out.append(v.body())
    step = 0.25
    xs = np.arange(e.OX0, e.OX1, step) + step / 2
    ys = np.arange(e.OY0, e.OY1, step) + step / 2
    X, Y = np.meshgrid(xs, ys)
    ok = fits(X, Y)
    w = np.full(X.shape, np.inf)
    w[ok] = stiff(np.column_stack([X[ok], Y[ok]]))
    for colour, mask in ((OK_C, ok & (w <= LIMIT)), (FIFTH_C, ok & (w > LIMIT))):
        d = []
        for r, yy in enumerate(ys):                                   # one rectangle per run of cells in a row
            row = mask[r]
            c = 0
            while c < len(row):
                if row[c]:
                    c1 = c
                    while c1 < len(row) and row[c1]:
                        c1 += 1
                    (a, b), (cx, cy) = v.p(xs[c1 - 1] + step / 2, yy - step / 2), v.p(xs[c] - step / 2, yy + step / 2)
                    d.append(f"M{a:.3f} {b:.3f}H{cx:.3f}V{cy + 0.05:.3f}H{a:.3f}Z")
                    c = c1
                else:
                    c += 1
        out.append(f'<path d="{"".join(d)}" fill="{colour}" fill-opacity="0.55"/>')
    # the Dock's side, hatched
    (hx0, hy0), (hx1, hy1) = v.p(e.OX1, DOCK_Y), v.p(e.OX0, e.OY1)
    out.append('<defs><pattern id="h" width="2.2" height="2.2" patternUnits="userSpaceOnUse" '
               'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="2.2" stroke="#8e8e93" stroke-width="0.25"/>'
               f'</pattern><clipPath id="c">{v.rrect(e.OX0, e.OY0, e.OX1, e.OY1, e.R_OUT, "")}</clipPath></defs>')
    out.append(f'<rect x="{hx0:.2f}" y="{hy0:.2f}" width="{hx1 - hx0:.2f}" height="{hy1 - hy0:.2f}" fill="url(#h)" '
               'clip-path="url(#c)"/>')
    out.append(v.hidden())
    for k in sorted({p for ps in OPTIONS.values() for p in ps} - {OPTIONS["E"][0]}):
        out.append(v.circle(*k, KEY_D, f'fill="none" stroke="{INK}" stroke-width="0.35"'))
    out.append(v.circle(*OPTIONS["E"][0], KEY_D, f'fill="none" stroke="{INK}" stroke-width="0.35" stroke-dasharray="1 0.7"'))
    for letter, ps in OPTIONS.items():
        if letter == "C":
            continue
        cx, cy = v.p(*ps[0])
        out.append(text(cx, cy + 1.6, letter, 4.4, 600, INK, "middle"))
    # orientation
    tl, tr = v.p(e.OX1, e.OY0), v.p(e.OX0, e.OY0)
    out.append(text(tl[0], tl[1] - 3, "left, seen from the back", 2.8, 300, GREY))
    out.append(text(tr[0], tr[1] - 3, "right, seen from the back", 2.8, 300, GREY, "end"))
    out.append(text((tl[0] + tr[0]) / 2, tl[1] - 3, "top", 2.8, 300, GREY, "middle"))
    bl = v.p(e.OX1, e.OY1)
    out.append(f'<line x1="{bl[0]:.2f}" y1="{bl[1] + 9:.2f}" x2="{bl[0] + 50:.2f}" y2="{bl[1] + 9:.2f}" '
               f'stroke="{INK}" stroke-width="0.4"/>' + "".join(
                   f'<line x1="{bl[0] + d:.2f}" y1="{bl[1] + 7.5:.2f}" x2="{bl[0] + d:.2f}" y2="{bl[1] + 10.5:.2f}" '
                   f'stroke="{INK}" stroke-width="0.4"/>' for d in (0, 50)))
    out.append(text(bl[0] + 52, bl[1] + 10, "50 mm", 2.8, 300, GREY))
    # the front, for orientation: A seen through the body
    fs = 0.42
    fx0, fy0 = 22, bl[1] + 20
    fv = lambda x, y: (fx0 + (x - e.OX0) * fs, fy0 + (y - e.OY0) * fs)          # noqa: E731
    def frr(x0, y0, x1, y1, r, style):
        (a, b), (c, d) = fv(x0, y0), fv(x1, y1)
        return f'<rect x="{a:.2f}" y="{b:.2f}" width="{c - a:.2f}" height="{d - b:.2f}" rx="{r * fs:.2f}" {style}/>'
    lens, win = e.lens_outline()
    out.append(frr(e.OX0, e.OY0, e.OX1, e.OY1, e.R_OUT, f'fill="{BODY}" stroke="{EDGE_C}" stroke-width="0.2"'))
    out.append(frr(*lens, 'fill="#1d1d1f"'))
    out.append(frr(*win, 'fill="#ffffff"'))
    ax_, ay_ = fv(*OPTIONS["A"][0])
    out.append(f'<circle cx="{ax_:.2f}" cy="{ay_:.2f}" r="{KEY_D / 2 * fs:.2f}" fill="none" stroke="{INK}" '
               'stroke-width="0.3" stroke-dasharray="0.8 0.5"/>')
    out.append(text(ax_, ay_ + 1.1, "A", 3.0, 600, INK, "middle"))
    out.append(lines(fx0 + (e.OX1 - e.OX0) * fs + 6, fy0 + 6, [
        "The same Core seen from the front.", "A lies behind the screen's top right:",
        "left and right swap when it is turned."], 2.8, fill=GREY))
    # legend
    lx, ly = 135, 44
    def swatch(y, colour, opacity=0.55, pattern=False, dashed=False, ring=False):
        if pattern:
            return f'<rect x="{lx}" y="{y - 3.2}" width="6" height="4" fill="url(#h)" stroke="#8e8e93" stroke-width="0.2"/>'
        if dashed:
            return (f'<line x1="{lx}" y1="{y - 1.2}" x2="{lx + 6}" y2="{y - 1.2}" stroke="{GREY}" stroke-width="0.25" '
                    'stroke-dasharray="1.2 0.8"/>')
        if ring:
            return f'<circle cx="{lx + 3}" cy="{y - 1.2}" r="2.4" fill="none" stroke="{INK}" stroke-width="0.35"/>'
        return (f'<rect x="{lx}" y="{y - 3.2}" width="6" height="4" fill="{colour}" fill-opacity="{opacity}" '
                'stroke="#c7c7cc" stroke-width="0.2"/>')
    items = [
        (dict(colour=OK_C), ["The key fits, and one of today's four screws holds the board:",
                             f"it bends less than {LIMIT} mm when the {FORCE:.0f} N switch is pressed. Firm."]),
        (dict(colour=FIFTH_C), ["The key fits, but the board would give under the switch:",
                                "it needs a fifth screw beside it."]),
        (dict(colour="#ffffff", opacity=1), ["Not coloured: no room. The rounded rear edge, the screw posts,",
                                             "the antenna, the magnets, the lock nut, the contact part, or the",
                                             "switch would not be on the board."]),
        (dict(colour=None, pattern=True), ["The Dock lies against this part of the back (roughly:",
                                           "the Docks are to be drawn again). A key here cannot be",
                                           "reached on a Dock."]),
        (dict(colour=None, dashed=True), ["Inside, not seen from outside: the board, the antenna,",
                                          "the screw posts, the magnets, the lock nut's post and",
                                          "the contact part's housing."]),
        (dict(colour=None, ring=True), ["The options on the next page, with the key (11 mm).",
                                        "E (dashed ring) moves the top corner screw 7 mm down;",
                                        "the map is drawn with today's screws."]),
    ]
    y = ly
    for kw, rows in items:
        out.append(swatch(y, **kw))
        out.append(lines(lx + 10, y, rows, 3.0))
        y += len(rows) * 3.0 * 1.45 + 4.5
    out.append(lines(lx, y + 4, [
        "Fixed for every option: the key is flush (its face 0.10 mm behind the rear face),",
        f"the switch is a C&K KMR231G ({FORCE:.0f} N, a clear click) on the back of the board, right",
        "under the key. Seen from the front, left and right swap: A is behind the screen's top right.",
    ], 3.0, fill=GREY))
    return page("".join(out))


def page_options(stiff):
    s = 0.64
    out = [text(20, 17, "The options", 7, 500),
           text(20, 24.5, "Seen from the back. The key is flush with the rear face; it shows only by its thin ring.",
                3.2, 300, GREY)]
    cap = {
        "today": ("Today", ["No key on the back. The service switch is", "pressed with a pin through a slot in the",
                            "bottom wall."]),
        "A": ("A  Top left", ["For the right hand: hold the right edge (seen", "from the front), index finger on the key.",
                              "The corner screw holds the board."]),
        "B": ("B  Top right", ["The same for the left hand. Behind it, inside,", "the Wi-Fi module.",
                               "The corner screw holds the board."]),
        "C": ("C  Both top corners", ["Either hand. Two keys: the menu becomes", "'next' and 'select'.",
                                      "One more free pin of the P4 is used."]),
        "D": ("D  Top centre", ["Either hand, alike. Far from the screws:", "a fifth screw beside the switch.",
                                "In line with the lock hole and the contacts."]),
        "E": ("E  Tighter into the corner", ["Like A, 3.5 mm nearer the side and 6 mm higher.",
                                             "The corner screw moves 7 mm down (inside,", "not seen)."]),
    }
    order = ["today", "A", "B", "C", "D", "E"]
    bw, bh = (e.OX1 - e.OX0) * s, (e.OY1 - e.OY0) * s
    for n, key in enumerate(order):
        col, row = n % 3, n // 3
        x0, y0 = 20 + col * (bw + 36), 32 + row * (bh + 27)
        v = View(x0, y0, s)
        out.append(v.body(OPTIONS.get(key, [])))
        title, rows = cap[key]
        out.append(text(x0, y0 + bh + 6, title, 3.6, 500))
        sub = []
        if key in OPTIONS:
            sx, sy = edges(*OPTIONS[key][0])
            sub = [f"{sx:.0f} mm from the side, {sy:.0f} mm from the top" if key not in ("D", "C") else
                   (f"{sy:.0f} mm from the top, in the middle" if key == "D" else
                    f"each {sx:.0f} mm from its side, {sy:.0f} mm from the top")]
        out.append(lines(x0, y0 + bh + 10.8, sub + rows, 2.6, fill=GREY))
    return page("".join(out))


def page_section():
    s = 8.0                                                            # 8 : 1
    out = [text(20, 17, "Section through the key", 7, 500),
           text(20, 24.5, "8 : 1. The same for every option. The rear face at the bottom, the display above the board.",
                3.2, 300, GREY)]
    x0, zb = 112, 135                                                  # sheet x of the key's axis, sheet y of the rear face
    Z = lambda z: zb - (z - e.Z_REAR) * s                              # noqa: E731
    X = lambda x: x0 + x * s                                           # noqa: E731

    def box(xa, xb, za, zb_, colour, stroke=False):
        st = ' stroke="#8e8e93" stroke-width="0.2"' if stroke else ""
        return (f'<rect x="{X(min(xa, xb)):.2f}" y="{Z(max(za, zb_)):.2f}" width="{abs(xb - xa) * s:.2f}" '
                f'height="{abs(zb_ - za) * s:.2f}" fill="{colour}"{st}/>')
    half = 9.0
    hr, fr, kr = HOLE_D / 2, FLANGE_D / 2, KEY_D / 2
    face_z, flange_z, plunger_z = e.Z_REAR + 0.10, e.Z_FLOOR + 0.6, -m.PCB_T - 1.9
    out += [box(-half, -hr, e.Z_REAR, e.Z_FLOOR, BODY), box(hr, half, e.Z_REAR, e.Z_FLOOR, BODY),
            box(-kr, kr, face_z, e.Z_FLOOR, KEY_C, True), box(-fr, fr, e.Z_FLOOR, flange_z, KEY_C, True),
            box(-1.0, 1.0, flange_z, plunger_z, KEY_C, True),
            box(-2.1, 2.1, -m.PCB_T - 1.4, -m.PCB_T, "#8e8e93"), box(-0.8, 0.8, plunger_z, -m.PCB_T - 1.4, "#3a3a3c"),
            box(-2.5, -2.1, -m.PCB_T - 0.25, -m.PCB_T, GOLD), box(2.1, 2.5, -m.PCB_T - 0.25, -m.PCB_T, GOLD),
            box(-half, half, -m.PCB_T, 0, "#3f7d4f")]
    lx = X(half) + 12

    def label(x, z, t, ty=None):
        ty = Z(z) if ty is None else ty
        return (f'<polyline points="{X(x):.2f},{Z(z):.2f} {lx - 8:.2f},{Z(z):.2f} {lx - 2:.2f},{ty:.2f}" fill="none" '
                f'stroke="{GREY}" stroke-width="0.2"/>' + text(lx, ty + 1.1, t, 3.0, 300, INK))
    out += [label(half - 1, -m.PCB_T / 2, "board, 1.2 mm; its parts are on the other side, facing the display", Z(0) - 6),
            label(2.1, -m.PCB_T - 0.7, "switch C&K KMR231G, 1.9 mm high: 3 N, 0.25 mm to the click"),
            label(fr - 0.3, (e.Z_FLOOR + flange_z) / 2, "flange, 13.4 mm: keeps the key in", Z(flange_z) + 4),
            label(half - 1, (e.Z_REAR + e.Z_FLOOR) / 2, "floor of the body, 1.6 mm", Z(e.Z_FLOOR) + 6),
            label(kr - 1, (face_z + e.Z_FLOOR) / 2 - 0.3, "key, 11 mm: its face 0.10 mm behind the rear face", Z(e.Z_REAR) + 4)]
    out.append(f'<line x1="{X(-half - 4):.2f}" y1="{Z(e.Z_REAR):.2f}" x2="{X(half + 1):.2f}" y2="{Z(e.Z_REAR):.2f}" '
               f'stroke="{INK}" stroke-width="0.25" stroke-dasharray="2 1"/>')
    out.append(text(X(-half - 4), Z(e.Z_REAR) + 5, "rear face", 3.0, 300, GREY))
    out.append(lines(20, 168, [
        "The key rests on the switch without pressing it; pushed 0.25 mm it clicks, and the switch pushes it back.",
        "A table under the back or a Dock against it cannot reach a face 0.10 mm deep. It goes in from inside, before the board.",
        "Board back to the rear face: 4.6 mm. Drawn for the 3D prints; a moulded key would have a smaller gap round it.",
    ], 3.0, fill=GREY))
    return page("".join(out))


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    stiff = lambda pts: plate(HOLES_0, pts)                            # noqa: E731
    for letter, ps in OPTIONS.items():                                 # the figures the captions rest on
        holes = E_HOLES if letter == "E" else HOLES_0
        w = plate(holes, np.array(ps))
        ok = [bool(fits(np.array([x]), np.array([y]), holes)[0]) for x, y in ps]
        print(f"{letter}: key at {ps}, fits {ok}, board bends {', '.join(f'{v * 1000:.0f}' for v in w)} um at "
              f"{FORCE:.0f} N (edges seen from the back: {', '.join('%.1f / %.1f' % edges(*p) for p in ps)} mm)")
    pdfs = []
    for n, svg in enumerate((page_map(stiff), page_options(stiff), page_section()), 1):
        f = WORK / f"page{n}.svg"
        f.write_text(svg)
        pdf = WORK / f"page{n}.pdf"
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(pdf), str(f)], check=True)
        pdfs.append(str(pdf))
    subprocess.run(["pdfunite", *pdfs, str(OUT)], check=True)
    print(OUT)


if __name__ == "__main__":
    main()
