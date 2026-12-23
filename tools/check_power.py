#!/usr/bin/env python3
"""DC voltage drop and track current on the supply nets of the Core board. A calculation, not a measurement.

For each case of CASES the copper of one net (tracks, pads, zone fills as saved in the file) is put on a grid,
layer by layer; vias and plated holes join the layers; the stated current enters at the source pads and leaves
at the sink pads, and the grid is solved as a resistor network. Printed per case: the drop from the source to
each sink, the power lost in the copper, and the tracks that carry the most current with the temperature rise
IPC-2221's chart formula gives for them.

What it does not know: contact and solder resistance, the parts in the path (ferrites, switches, the spring
contacts), copper thinner than nominal, anything that changes with time. The currents are those of
docs/design-spec.md section 3 (a budget, not measured); cases marked "assumed" rest on a split nobody has
measured. There is no PASS or FAIL: no limit for these figures has been read from a data sheet yet. WARN marks
a track whose calculated rise is over 10 K (the project's figure).

Run from the repo root:  python3 tools/check_power.py [board.kicad_pcb] [--report FILE] [--only NET[,NET...]]
                         out/tools/cadenv/bin/python tools/check_power.py --selftest
Two stages: python3 (with pcbnew) reads the board into out/power/geom.json, then starts itself again under
out/tools/cadenv/bin/python (numpy, scipy, Pillow) to solve. --selftest solves strips whose resistance is known.
"""
import argparse
import json
import math
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "power"
SOLVER = ROOT / "out" / "tools" / "cadenv" / "bin" / "python"

SIGMA = 5.8e7       # copper, S/m at 20 C; about 0.39 % less conductance per kelvin above that
# JLCPCB JLC08121H-3313 (tools/layout/core.outline):
# copper thickness and the depth of each layer's middle below the top, mm.
LAYERS = {'F.Cu': (0.035, 0.0175), 'In1.Cu': (0.0152, 0.142), 'In2.Cu': (0.0152, 0.3572), 'In3.Cu': (0.0152, 0.4812), 'In4.Cu': (0.0152, 0.6964), 'In5.Cu': (0.0152, 0.8204), 'In6.Cu': (0.0152, 1.0356), 'B.Cu': (0.035, 1.1601)}
PLATING = 0.018     # copper in a hole wall, mm. ASSUMED: not read from the fabricator's page.
WARN_K = 10.0       # project figure

# net (last part of the name), sources, {sink part: amperes}, where the current comes from.
# A part named here stands for all its pads on that net; they share its current equally. "J4.1" names one pad.
# U13 is the 3.3 V converter: 0.91 A at 90 % (ASSUMED; tps62130.pdf p.20 Figure 9-10, read off the graph, gives about
# 94 % at 1 A from 5 V, so it draws a little less).
SPEC = "Rev E stress case at 5 V, including a separate accessory scenario"
CASES = [
    ("VIN", ["P1"], {"U6": 1.78}, f"{SPEC}: 5V_SYS budget at the accessory switch's highest limit"),
    ("VBUS", ["J1"], {"U6": 1.78}, f"{SPEC}: the same budget from the USB-C port"),
    ("5V_SYS", ["U6"], {"U13": 0.91, "U17": 0.080, "U9": 0.638, "U19": 0.15},
     f"{SPEC}: 3V3 peak at the 5 V side, V_ACC at the TPS2553's highest limit, "
     "U19 at -6 dB: the firmware's limit while V_ACC is on or on a Dock"),
    ("5V_SYS", ["U6"], {"U13": 0.91, "U17": 0.080, "U19": 0.50},
     "V_ACC off, U19's peak at full level into 6.8 ohm (efficiency 0.88 assumed)"),
    ("V_ACC", ["U9"], {"P1": 0.638}, f"{SPEC}: the TPS2553's highest limit"),
    ("V_ACC", ["U9"], {"J4": 0.638}, "the light line at the TPS2553's highest limit"),
    ("3V3", ["L101"], {"U2": 0.403, "L401": 0.31, "J2": 0.030, "U11": 0.005, "U4": 0.43, "U1": 0.050},
     f"{SPEC}: C5 transmit, backlight boost worst case, panel logic (IDD typical), ASSUMED 5 mA of IOVCC; "
     "ASSUMED: HP input 430 mA, flash and other 50 mA lumped at U1"),
    ("PHY_3V3", ["U17"], {"U7": 0.060, "U1": 0.020}, "U17, assumed 60 mA with straps plus 20 mA in P4 IO4/6"),
    ("VDD_HP", ["L201"], {"U1": 1.16},
     "ASSUMED upper bound: 430 mA at 3.3 V turned into 1.1 V at 90 %, shared equally by the four VDD_HP pins"),
    ("LED_A", ["D401"], {"J2": 0.03955}, "Rev E 5.62 ohm 1% backlight, full duty, initial tolerance"),
    ("LED_K", ["J2"], {"R409": 0.03955}, "as LED_A, the return through the sense resistor"),
    ("GND", ["P1"], {"U1": 0.45, "U2": 0.403, "U8": 0.31, "U9": 0.638, "U7": 0.060},
     "return of the cases above to the rear contacts; ASSUMED split, shows the size of the ground drop only"),
    ("GND", ["P1"], {"J4.1": 0.638}, "return of the light line to the rear contacts at the TPS2553's highest limit"),
]


# ---------------------------------------------------------------- stage 1: the board as plain data (pcbnew)

def extract(board_path, wanted):
    import pcbnew
    MM = 1e-6
    b = pcbnew.LoadBoard(str(board_path))
    lid = {name: b.GetLayerID(name) for name in LAYERS}
    name_of = {v: k for k, v in lid.items()}
    short = lambda net: net.split("/")[-1]
    nets = {n: {"tracks": [], "vias": [], "pads": [], "zones": {}} for n in wanted}

    def chain(c):
        return [(c.CPoint(i).x * MM, c.CPoint(i).y * MM) for i in range(c.PointCount())]

    def polys(ps):
        return [[chain(ps.Outline(i))] + [chain(ps.Hole(i, k)) for k in range(ps.HoleCount(i))] for i in range(ps.OutlineCount())]

    for t in b.GetTracks():
        n = short(t.GetNetname())
        if n not in nets:
            continue
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            nets[n]["vias"].append((p.x * MM, p.y * MM, t.GetDrillValue() * MM, t.GetWidth(pcbnew.F_Cu) * MM))
        elif t.GetClass() == "PCB_ARC":
            raise SystemExit("arc tracks are not handled")
        else:
            s, e = t.GetStart(), t.GetEnd()
            nets[n]["tracks"].append((b.GetLayerName(t.GetLayer()), s.x * MM, s.y * MM, e.x * MM, e.y * MM, t.GetWidth() * MM))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            n = short(p.GetNetname())
            if n not in nets:
                continue
            on = [name_of[l] for l in p.GetLayerSet().CuStack() if l in name_of]
            shapes = {l: polys(p.GetEffectivePolygon(lid[l], pcbnew.ERROR_INSIDE)) for l in on}
            pth = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
            nets[n]["pads"].append({"ref": fp.GetReference(), "num": p.GetNumber(), "x": p.GetPosition().x * MM,
                                    "y": p.GetPosition().y * MM, "drill": p.GetDrillSize().x * MM if pth else 0, "polys": shapes})
    for z in b.Zones():
        n = short(z.GetNetname())
        if n not in nets or z.GetIsRuleArea():
            continue
        for l in z.GetLayerSet().CuStack():
            if l in name_of:
                nets[n]["zones"].setdefault(name_of[l], []).extend(polys(z.GetFilledPolysList(l)))
    return nets


# ---------------------------------------------------------------- stage 2: grid and solve (numpy, scipy, Pillow)

def EDGE(a, b):
    """Conductance share of the link between two cells with copper shares a and b. The mean fits slanted tracks best
    (self-test: the smaller of the two reads 8 to 21 % high there, the mean 1 to 6 %)."""
    return (a + b) / 2


def solve(geo, sources, sinks, h=None, cells=1.2e6):
    """geo: one net of extract(). sources: [part]; sinks: {part: A}. Returns a dict of results, or {"error": ...}.
    h: grid step in mm; by default the finest of 0.025, 0.05, 0.1 that keeps the copper under `cells` cells."""
    import numpy as np
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    from scipy.sparse.linalg import spsolve
    from PIL import Image, ImageDraw

    pts = [(x, y) for l, x1, y1, x2, y2, w in geo["tracks"] for x, y in ((x1 - w, y1 - w), (x2 + w, y2 + w), (x1 + w, y1 + w), (x2 - w, y2 - w))]
    pts += [q for z in geo["zones"].values() for poly in z for q in poly[0]]
    pts += [q for p in geo["pads"] for shp in p["polys"].values() for poly in shp for q in poly[0]]
    pts += [(x + s * d, y + s * d) for x, y, _, d in geo["vias"] for s in (-1, 1)]
    if not pts:
        return {"error": "no copper on this net"}
    x0, y0 = min(p[0] for p in pts) - 0.2, min(p[1] for p in pts) - 0.2
    x1, y1 = max(p[0] for p in pts) + 0.2, max(p[1] for p in pts) + 0.2
    SS = 4      # each cell is drawn 4 x 4 and averaged: a cell holds the share of it that is copper

    def poly_area(q):
        return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) / 2
    area = sum(poly_area(poly[0]) for z in geo["zones"].values() for poly in z) \
        + sum(math.hypot(c - a, d - b) * w for _, a, b, c, d, w in geo["tracks"])
    if h is None:
        h = next((s for s in (0.025, 0.05, 0.1) if area / s ** 2 <= cells), 0.1)
    nx, ny = math.ceil((x1 - x0) / h), math.ceil((y1 - y0) / h)
    px = lambda q: ((q[0] - x0) / h * SS, (q[1] - y0) / h * SS)

    def draw(shapes):
        """Share of copper per cell for [(outline, hole, ...)] polygons; even-odd, so fractured fills are right.
        Pillow fills the pixels a polygon's edge touches: they count half, or every shape would be a pixel too wide."""
        img = np.zeros((ny * SS, nx * SS), np.uint8)
        for poly in shapes:
            xs, ys = [px(q)[0] for q in poly[0]], [px(q)[1] for q in poly[0]]
            bx0, by0 = max(0, int(min(xs)) - 1), max(0, int(min(ys)) - 1)
            bx1, by1 = min(nx * SS, int(max(xs)) + 2), min(ny * SS, int(max(ys)) + 2)
            if bx1 <= bx0 or by1 <= by0:
                continue
            part = Image.new("L", (bx1 - bx0, by1 - by0), 0)
            d = ImageDraw.Draw(part)
            d.polygon([(px(q)[0] - bx0, px(q)[1] - by0) for q in poly[0]], fill=2, outline=1)
            for hole in poly[1:]:
                d.polygon([(px(q)[0] - bx0, px(q)[1] - by0) for q in hole], fill=0, outline=1)
            np.maximum(img[by0:by1, bx0:bx1], np.asarray(part), out=img[by0:by1, bx0:bx1])
        return img.reshape(ny, SS, nx, SS).mean(axis=(1, 3), dtype=np.float32) / 2

    def track_shape(xa, ya, xb, yb, w):
        n = 12
        ang = math.atan2(yb - ya, xb - xa)
        arc = lambda cx, cy, a0: [(cx + w / 2 * math.cos(a0 + math.pi * k / n), cy + w / 2 * math.sin(a0 + math.pi * k / n)) for k in range(n + 1)]
        return [arc(xb, yb, ang - math.pi / 2) + arc(xa, ya, ang + math.pi / 2)]

    disc = lambda x, y, r: [[(x + r * math.cos(2 * math.pi * k / 24), y + r * math.sin(2 * math.pi * k / 24)) for k in range(24)]]
    layers = [l for l in LAYERS if l in geo["zones"] or any(t[0] == l for t in geo["tracks"]) or any(l in p["polys"] for p in geo["pads"])]
    cover = {}
    for l in layers:
        shapes = list(geo["zones"].get(l, []))
        shapes += [track_shape(*t[1:]) for t in geo["tracks"] if t[0] == l]
        shapes += [poly for p in geo["pads"] for poly in p["polys"].get(l, [])]
        shapes += [disc(x, y, d / 2) for x, y, _, d in geo["vias"]]
        c = draw(shapes)
        cover[l] = c
    index, count = {}, 0
    for l in layers:
        idx = np.full((ny, nx), -1, np.int64)
        m = cover[l] > 0.02
        idx[m] = np.arange(count, count + int(m.sum()))
        count += int(m.sum())
        index[l] = idx
    rows, cols, vals = [], [], []

    def link(a, b, g):
        rows.extend((a, b, a, b)), cols.extend((b, a, a, b)), vals.extend((-g, -g, g, g))

    R, C, G = [], [], []
    for l in layers:
        gs = SIGMA * LAYERS[l][0] * 1e-3            # sheet conductance, siemens
        idx, c = index[l], cover[l]
        for a, b, ca, cb in ((idx[:, :-1], idx[:, 1:], c[:, :-1], c[:, 1:]), (idx[:-1, :], idx[1:, :], c[:-1, :], c[1:, :])):
            m = (a >= 0) & (b >= 0)
            g = gs * EDGE(ca[m], cb[m])
            R += [a[m], b[m], a[m], b[m]]
            C += [b[m], a[m], a[m], b[m]]
            G += [-g, -g, g, g]
    BIG = 1e4       # a pad or a via's land is one potential: its cells hang on one node through this conductance
    extra = count

    def node_for(l, shapes):
        nonlocal extra
        m = (draw(shapes) > 0.5) & (index[l] >= 0)
        if not m.any():
            return None
        n = extra
        extra += 1
        for cell in index[l][m]:
            link(n, int(cell), BIG)
        return n

    def barrel(nodes, drill):
        """nodes: [(layer, node)] top to bottom. Joins neighbours through the hole wall between them."""
        wall = math.pi * (drill - PLATING) * PLATING * 1e-6          # m2
        for (la, na), (lb, nb) in zip(nodes, nodes[1:]):
            link(na, nb, SIGMA * wall / ((LAYERS[lb][1] - LAYERS[la][1]) * 1e-3))

    for x, y, drill, dia in geo["vias"]:
        barrel([(l, n) for l in layers if (n := node_for(l, [disc(x, y, dia / 2)])) is not None], drill)
    pad_nodes = {}
    for p in geo["pads"]:
        nodes = [(l, n) for l in layers if l in p["polys"] and (n := node_for(l, p["polys"][l])) is not None]
        if p["drill"]:
            barrel(nodes, p["drill"])
        for key in (p["ref"], f'{p["ref"]}.{p["num"]}'):
            pad_nodes.setdefault(key, []).append((p["num"], [n for _, n in nodes]))
    n_all = extra
    A = sp.coo_matrix((np.concatenate(G + [np.array(vals)]), (np.concatenate(R + [np.array(rows, np.int64)]),
                       np.concatenate(C + [np.array(cols, np.int64)]))), shape=(n_all, n_all)).tocsr()
    missing = [r for r in list(sources) + list(sinks) if not any(nodes for _, nodes in pad_nodes.get(r, []))]
    if missing:
        return {"error": f"no pad of {', '.join(missing)} on this net"}
    src = [n for r in sources for _, nodes in pad_nodes[r] for n in nodes[:1]]
    _, comp = connected_components(A, directed=False)
    live = comp == comp[src[0]]
    inj = np.zeros(n_all)
    result = {"h": h, "cells": count, "layers": layers, "sinks": {}, "open": []}
    for ref, amps in sinks.items():
        pads = [(num, nodes[0]) for num, nodes in pad_nodes[ref] if nodes]
        joined = [(num, n) for num, n in pads if live[n]]
        result["open"] += [f"{ref}.{num}" for num, n in pads if not live[n]]
        for num, n in joined:
            inj[n] -= amps / len(joined)
    fixed = np.zeros(n_all, bool)
    fixed[[n for n in src if live[n]]] = True
    result["open"] += [f"source pad {i}" for i, n in enumerate(src) if not live[n]]
    free = live & ~fixed
    v = np.zeros(n_all)
    v[free] = spsolve(A[free][:, free].tocsc(), inj[free])
    for ref, amps in sinks.items():
        # Preserve every split exposed-pad land when taking the worst voltage.
        got = [-v[n] for _, nodes in pad_nodes[ref] for n in nodes[:1] if live[n]]
        if got:
            result["sinks"][ref] = {"amps": amps, "drop_mV": max(got) * 1e3, "pads": len(got)}
    result["loss_mW"] = float((inj * v).sum() * 1e3)
    # current in each track, from the fall of the potential along its middle; tracks inside a pour are left out
    hot = []
    for l, xa, ya, xb, yb, w in geo["tracks"]:
        L = math.hypot(xb - xa, yb - ya)
        if L < max(0.6, 3 * w):
            continue
        ux, uy = (xb - xa) / L, (yb - ya) / L
        d = min(L / 4, 0.5)
        cell = lambda x, y: (min(ny - 1, max(0, int((y - y0) / h))), min(nx - 1, max(0, int((x - x0) / h))))
        mx, my = (xa + xb) / 2, (ya + yb) / 2
        side = [cover[l][cell(mx - s * uy * (w / 2 + 2.5 * h), my + s * ux * (w / 2 + 2.5 * h))] for s in (-1, 1)]
        ia, ib = (index[l][cell(mx - s * ux * d, my - s * uy * d)] for s in (1, -1))
        if max(side) > 0.5 or ia < 0 or ib < 0 or not (live[ia] and live[ib]):
            continue
        amps = abs(v[ia] - v[ib]) / (2 * d * 1e-3) * SIGMA * LAYERS[l][0] * 1e-3 * w * 1e-3
        mil2 = (w / 0.0254) * (LAYERS[l][0] / 0.0254)
        k = 0.048 if l in ("F.Cu", "B.Cu") else 0.024       # IPC-2221's chart formula: I = k dT^0.44 A^0.725
        rise = (amps / (k * mil2 ** 0.725)) ** (1 / 0.44)
        hot.append((rise, amps, l, w, L, mx, my))
    result["hot"] = sorted(hot, reverse=True)[:4]
    return result


def selftest():
    """Strips of known resistance: R = L / (sigma t w), and a via between two layers."""
    def strip(layer, a, b, w, pad=0.4):
        ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)
        sq = lambda c: [[[(c[0] + sx * pad / 2 * ux - sy * w / 2 * uy, c[1] + sx * pad / 2 * uy + sy * w / 2 * ux)
                          for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]]]
        return [(layer, *a, *b, w)], lambda ref, c, l=layer: {"ref": ref, "num": "1", "x": c[0], "y": c[1], "drill": 0, "polys": {l: sq(c)}}
    worst = 0.0
    for name, a, b, w, layer in (("straight 0.2 mm", (0, 0), (20, 0), 0.2, "F.Cu"), ("45 degrees 0.2 mm", (0, 0), (14, 14), 0.2, "F.Cu"),
                                 ("22.5 degrees 0.2 mm", (0, 0), (18, 7.456), 0.2, "F.Cu"), ("straight 0.5 mm inner", (0, 0), (20, 0), 0.5, "In2.Cu"),
                                 ("30 degrees 0.1 mm", (0, 0), (17, 9.815), 0.1, "B.Cu")):
        tracks, pad = strip(layer, a, b, w)
        geo = {"tracks": tracks, "vias": [], "zones": {}, "pads": [pad("S", a), pad("K", b)]}
        L = math.dist(a, b) - 0.4                   # between the facing edges of the two pads
        want = L * 1e-3 / (SIGMA * LAYERS[layer][0] * 1e-3 * w * 1e-3) * 1e3
        r = solve(geo, ["S"], {"K": 1.0})
        got, amps = r["sinks"]["K"]["drop_mV"], r["hot"][0][1]
        worst = max(worst, abs(got / want - 1), abs(amps - 1))
        print(f"{name:24s} grid {r['h']} mm: {got:8.3f} mOhm, formula {want:8.3f} mOhm, {100 * (got / want - 1):+5.1f} %; track current {amps:.3f} A for 1 A")
    # two strips on F.Cu and B.Cu joined by one 0.45 / 0.2 mm via
    t1, pad1 = strip("F.Cu", (0, 0), (5, 0), 0.3)
    t2, pad2 = strip("B.Cu", (5, 0), (10, 0), 0.3)
    geo = {"tracks": t1 + t2, "vias": [(5, 0, 0.2, 0.45)], "zones": {}, "pads": [pad1("S", (0, 0)), pad2("K", (10, 0))]}
    wall = math.pi * (0.2 - PLATING) * PLATING * 1e-6
    r_via = (LAYERS["B.Cu"][1] - LAYERS["F.Cu"][1]) * 1e-3 / (SIGMA * wall) * 1e3
    r_cu = 2 * (5 - 0.2 - 0.225) * 1e-3 / (SIGMA * 0.035e-3 * 0.3e-3) * 1e3    # pad edge to the via land's edge, twice
    got = solve(geo, ["S"], {"K": 1.0})["sinks"]["K"]["drop_mV"]
    worst = max(worst, abs(got / (r_via + r_cu) - 1))
    print(f"{'two layers and a via':24s} {got:8.3f} mOhm, formula {r_via + r_cu:8.3f} mOhm (via {r_via:.3f}), {100 * (got / (r_via + r_cu) - 1):+5.1f} %")
    print(f"check_power.py self-test: worst deviation {100 * worst:.1f} %")
    return worst


def report(geom, only, out):
    say = lambda s="": (print(s), out.append(s))
    say(f"Supply check of {geom['board']}")
    say(f"File date {geom['date']}; a calculation at 20 C with nominal copper, hole wall {PLATING} mm (assumed); zone fills as saved")
    say(f"Self-test of the method, worst deviation from the formula: {geom['selftest']:.1f} %")
    warn = 0
    for net, sources, sinks, basis in CASES:
        if only and net not in only:
            continue
        refs = {p["ref"] for p in geom["nets"][net]["pads"]}
        say()
        say(f"== {net}: from {', '.join(sources)} to " + ", ".join(f"{r} {a:g} A" for r, a in sinks.items()))
        say(f"   currents: {basis}")
        r = solve(geom["nets"][net], sources, sinks)
        if "error" in r:
            say(f"INFO      {net}: not calculated: {r['error']}")
            continue
        say(f"   grid {r['h']} mm, {r['cells']} cells on {', '.join(r['layers'])}")
        for ref, s in r["sinks"].items():
            say(f"INFO      {net} drop at {ref}: {s['drop_mV']:.1f} mV at {s['amps']:g} A ({s['pads']} pad{'s' if s['pads'] > 1 else ''})")
        for name in r["open"]:
            say(f"WARN      {net}: {name} is not joined to the source by copper")
            warn += 1
        say(f"INFO      {net} power lost in the copper: {r['loss_mW']:.1f} mW")
        for rise, amps, l, w, L, x, y in r["hot"]:
            tag = "WARN" if rise > WARN_K else "INFO"
            warn += tag == "WARN"
            say(f"{tag:9s} {net} track {w:.3f} mm on {l} at ({x:.2f}, {y:.2f}), {L:.1f} mm long: {amps:.2f} A, "
                f"{amps / (w * LAYERS[l][0]):.0f} A/mm2, rise {rise:.0f} K (IPC-2221 formula)")
    say()
    say(f"Summary: {warn} WARN. Not covered: contact, solder and part resistance, copper tolerance, heating by neighbours, anything dynamic.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", nargs="?", default=str(ROOT / "hardware" / "core" / "maratus-core.kicad_pcb"))
    ap.add_argument("--report")
    ap.add_argument("--only", metavar="NET[,NET...]")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--solve", metavar="GEOM", help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.selftest:
        return 0 if selftest() < 0.08 else 1
    if args.solve:
        geom = json.loads(pathlib.Path(args.solve).read_text())
        geom["selftest"] = 100 * selftest()
        print()
        lines = []
        report(geom, set(args.only.split(",")) if args.only else None, lines)
        if args.report:
            pathlib.Path(args.report).write_text("\n".join(lines) + "\n")
        return 0
    import datetime
    board = pathlib.Path(args.board).resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    geom = {"board": str(board.relative_to(ROOT) if board.is_relative_to(ROOT) else board.name), "date": datetime.datetime.fromtimestamp(board.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
            "nets": extract(board, {c[0] for c in CASES})}
    (OUT / "geom.json").write_text(json.dumps(geom))
    cmd = [str(SOLVER), __file__, "--solve", str(OUT / "geom.json")]
    cmd += ["--report", args.report] if args.report else []
    cmd += ["--only", args.only] if args.only else []
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    sys.exit(main())
