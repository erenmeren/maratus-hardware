#!/usr/bin/env python3
"""Measure a board of the Core against the layout rules of docs/layout-brief.md.

Prints a length report: per group a table of the lines and one line per rule,
PASS / FAIL / EXCEPTION / WARN / INFO, with the measured value, the limit and where the limit comes
from (Espressif, the PHY's data sheet, the Rev D nominal geometry, check_impedance and revd_impedance, or the project's own figure).
Lengths are pin-to-pin paths through the tracks: pad centre to pad centre, vias add no length.
The board is only read. Zone fills are taken as saved in the file: refill the zones (B in the
KiCad GUI) and save before measuring an edited board.

Run from the repo root:  python3 tools/check_layout.py [board.kicad_pcb] [--report FILE] [--only GROUP[,GROUP...]]
Default board: hardware/core/maratus-core.kicad_pcb. --report also writes the report to FILE.
--only runs only the named blocks (general, dsi, usb, sdio, crystal, rmii, eth, supplies, decoupling); G3, G4
and G5 then judge only the fast nets of the named groups (with none named: all). A block whose
parts, pads or nets are not on the board prints one FAIL line saying what is missing.
Exit code 1 if any rule is FAIL, else 0. Only the bounded Rev D geometry deviations below may be
reported as EXCEPTION. Missing links and regressions remain failures.

Additional Rev D regression checks. Limits marked judged are the
project's, not a data sheet's:
  G8  no part with pads on the back but SW701, D703 and P1 (owner's ruling of 2026-12-14).
  X6  no track or via of another net (GND excepted) within 0.3 mm of the copper of Y1's and Y2's nets (judged; HDG
      p.25 "as far away as possible"); tracks inside U1's or U7's courtyard (the neighbouring pins) are INFO.
  E4  copper from each Ethernet contact of P1 to its first clamp (D501, D604, D605, whichever is first): at most
      5 mm and no via before it (judged).  U4: the same figure for the accessory USB pair and D603 (INFO).
  V5  each P4 supply pin against its own capacitors as the p4-core sheet assigns them (as tools/pcb.py decoupling()):
      straight distance, copper path (through the plane when no track joins them: two vias) and vias, against the
      greatest copper and the via the PDN study of 2026-12-14 allows each capacitor (table DECAP, judged). The copper
      is counted as the study's table D counts it, "from the pin's pad to the capacitor's pad": the track outside
      the two pads (the path from pad centre to pad centre, 0.6 mm more, is printed beside it).
  V6  the capacitors of a pin stand in the sheet's order, nearest first.
  V7  the ADC pins 17 to 20 against their 100 nF: at most 3.0 mm of copper between the pads (judged; HDG p.19 gives
      no figure).
  V8  the LDO links VDD_FLASH 71-30, VDD_PSRAM 72-59 and 72-67, VDD_MIPI 73-41: at most 10 mm and 2 vias (judged);
      width and layers INFO (Espressif gives no width for these rails).
A part that is not on the board is named "part not on this board"; the rule then fails where it needs the part.
"""
import argparse
import collections
import heapq
import importlib
import math
import pathlib
import re
import sys
import textwrap
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sch  # noqa: E402

import pcbnew  # noqa: E402

# The 10 mm design goal still applies to every LDO. Only the physically longer
# FLASH pin pair can be referred for review, subject to both branch checks.
EXCEPTIONS = {
    ("V8", "71-30"): "10.65 mm direct distance before routing. Review FLASH at the load",
}

MM, MIL = 1e-6, 0.0254
TOL = 0.002      # width and gap tolerance, mm
ENTRY = 1.0      # pad entry: path length next to each pad that the width and gap rules ignore, mm
STEP = 0.05      # sampling step along a track centre line, mm
SIDE = 0.3       # edge gap up to which the two lines of a pair count as running side by side, mm
VOID = 0.5       # longest run without reference copper that counts as an antipad, mm
REF = {"F.Cu": "In1.Cu", "In2.Cu": "In3.Cu", "B.Cu": "In6.Cu"}     # the plane next to each signal layer
GND_PLANES, SUPPLY = ("In1.Cu", "In3.Cu", "In6.Cu"), "In4.Cu"                # tools/critical.py
W50, W90, W100, GAP = 0.1509, 0.1356, 0.1041, 0.1501
INNER = "In2.Cu"                                                   # there the same impedances have other widths
W_IN, GAP_IN = {W50: 0.1080, W90: 0.1384, W100: 0.1000}, 0.2080   # tools/critical.py W50_IN, W90_IN, W100_IN, GAP_IN
STACKUP = ("JLCPCB JLC08121H-3313, 8 layers, 1.2 mm: F.Cu over In1.Cu (GND), B.Cu over In6.Cu (GND), 0.0994 mm; "
           "In2.Cu between In1.Cu and In3.Cu (GND); "
           "50 ohm 0.1509 mm, 90 ohm pair 0.1356/0.1501 mm, 100 ohm pair 0.1041/0.1501 mm on the outer layers; "
           "on In2.Cu 0.1080 mm, 0.1384/0.2080 mm, 0.1000/0.2080 mm")
ESP, PRJ, FAB, PHY = "Espressif", "project", "Rev D nominal geometry, check_impedance and revd_impedance", "IP101G data sheet p.55"

DSI = [("/DSI_CLK_P", "/DSI_CLK_N"), ("/DSI_D0_P", "/DSI_D0_N"), ("/DSI_D1_P", "/DSI_D1_N")]
USB = [("/USBC_DP", "/USBC_DN"), ("/misc/USB_LINK_DP", "/misc/USB_LINK_DN"), ("/USBC_CONN_DP", "/USBC_CONN_DN"), ("/ACC_USB_DP", "/ACC_USB_DN")]
SDIO = ["/SDIO_CLK", "/SDIO_CMD", "/SDIO_D0", "/SDIO_D1", "/SDIO_D2", "/SDIO_D3"]
XTAL = ["/p4-core/XTAL_P", "/p4-core/XTAL_N", "/p4-core/XTAL_P_X", "/p4-core/XTAL_N_X"]
RMII = ["/RMII_REF_CLK", "/RMII_TXD0", "/RMII_TXD1", "/RMII_TX_EN", "/RMII_RXD0", "/RMII_RXD1",
        "/RMII_CRS_DV", "/ETH_REFCLK_ALT", "/ethernet/PHY_CLKO"]
ETH = [("/ETH_TX_P", "/ETH_TX_N"), ("/ETH_RX_P", "/ETH_RX_N")]
DCDC = ["/p4-core/VDD_HP_SW", "/p4-core/FB_DCDC", "/p4-core/EN_DCDC"]
SUPPLIES = ["VDD_HP", "VDD_FLASH", "VDD_PSRAM", "VDD_MIPI", "/p4-core/VDDO_4", "3V3", "PHY_3V3"]
BACK = {"SW701", "D703", "P1"}                                     # the only parts on the back (owner, 2026-12-14)
XTAL_Y2 = ["/ethernet/PHY_XI", "/ethernet/PHY_XO", "/ethernet/PHY_X2"]   # Y2's nets
CLEAR = 0.3      # other-net copper from a crystal net, mm: judged (crystal study of 2026-12-14)
CLAMP_MAX = 5.0  # mm of copper from a rear contact to its first clamp: judged (owner's item 4 of 2026-12-14)
# Greatest copper from a P4 supply pin to each of its capacitors, in the sheet's order (nearest first), and whether a via
# may stand in the path (1) or not (0): the PDN study of 2026-12-14, its table D with the corrections of its check.
# Judged targets: Espressif asks for the capacitors "near" the pins (HDG p.11-12, p.24) and gives no distance.
DECAP = {"9": ((2.5, 0), (4.0, 1)), "21": ((2.0, 0),), "26": ((1.5, 0), (2.5, 0)), "30": ((3.5, 0), (3.5, 0)),
         "41": ((1.0, 0), (1.5, 0), (2.0, 0)), "51": ((3.0, 1), (3.0, 1), (3.0, 1)), "54": ((1.5, 0), (2.5, 0)),
         "59": ((1.5, 0), (2.5, 0)), "62": ((2.0, 0),), "67": ((1.5, 0), (2.5, 0)), "71": ((2.5, 0),), "72": ((2.0, 0),),
         "73": ((2.5, 0),), "74": ((3.5, 1),), "75": ((1.5, 0), (2.5, 0), (3.0, 0)), "76": ((1.5, 0), (3.0, 0)),
         "77": ((1.5, 0), (2.5, 0), (3.0, 0)), "85": ((2.0, 0),), "91": ((1.5, 0), (2.5, 0)), "96": ((2.0, 0),),
         "101": ((2.0, 0),), "102": ((2.5, 0), (4.0, 1))}
ADC_PINS, ADC_MAX = ("17", "18", "19", "20"), 3.0                  # HDG p.19 "near the pin", no figure: 3.0 mm judged
LDO_LINKS = (("VDD_FLASH", "71", "30"), ("VDD_PSRAM", "72", "59"), ("VDD_PSRAM", "72", "67"), ("VDD_MIPI", "73", "41"))
LINK_MAX, LINK_VIAS = 10.0, 2                                      # judged (baseline of 2026-12-14, F7)

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("board", nargs="?", default=str(sch.CORE / f"{sch.PROJECT}.kicad_pcb"))
ap.add_argument("--report")
ap.add_argument("--only", metavar="GROUP[,GROUP...]",
                help="general, dsi, usb, sdio, crystal, rmii, eth, supplies, decoupling; default all")
args = ap.parse_args()
board = pathlib.Path(args.board).resolve()
b = pcbnew.LoadBoard(str(board))
LID = {b.GetLayerName(l): l for l in b.GetEnabledLayers().CuStack()}


def xy(v):
    return (v.x * MM, v.y * MM)


def V(p):
    return pcbnew.VECTOR2I(int(round(p[0] / MM)), int(round(p[1] / MM)))


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def pt_seg(p, a, c):
    """Distance from p to segment a-c, parameter t of the projection (unclamped), nearest point."""
    dx, dy = c[0] - a[0], c[1] - a[1]
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2
    tt = min(1.0, max(0.0, t))
    q = (a[0] + tt * dx, a[1] + tt * dy)
    return dist(p, q), t, q


def seg_gap(s, r):
    """Edge-to-edge distance of two tracks on one layer."""
    (_, w, a, c), (_, w2, a2, c2) = s, r

    def side(p, q, o):
        return (q[0] - p[0]) * (o[1] - p[1]) - (q[1] - p[1]) * (o[0] - p[0])
    if side(a, c, a2) * side(a, c, c2) < 0 and side(a2, c2, a) * side(a2, c2, c) < 0:
        return -(w + w2) / 2
    d = min(pt_seg(a, a2, c2)[0], pt_seg(c, a2, c2)[0], pt_seg(a2, a, c)[0], pt_seg(c2, a, c)[0])
    return d - (w + w2) / 2


def arc_points(s, m, e):
    """Polyline of an arc track through start, mid, end, pieces of at most 0.1 mm."""
    d = 2 * (s[0] * (m[1] - e[1]) + m[0] * (e[1] - s[1]) + e[0] * (s[1] - m[1]))
    if abs(d) < 1e-12:
        return [s, e]
    ux = ((s[0] ** 2 + s[1] ** 2) * (m[1] - e[1]) + (m[0] ** 2 + m[1] ** 2) * (e[1] - s[1])
          + (e[0] ** 2 + e[1] ** 2) * (s[1] - m[1])) / d
    uy = ((s[0] ** 2 + s[1] ** 2) * (e[0] - m[0]) + (m[0] ** 2 + m[1] ** 2) * (s[0] - e[0])
          + (e[0] ** 2 + e[1] ** 2) * (m[0] - s[0])) / d
    r = dist(s, (ux, uy))
    a0, am, a1 = (math.atan2(p[1] - uy, p[0] - ux) for p in (s, m, e))
    d1, d2 = (am - a0) % (2 * math.pi), (a1 - a0) % (2 * math.pi)
    sweep = d2 if d1 < d2 else d2 - 2 * math.pi
    n = max(2, math.ceil(r * abs(sweep) / 0.1))
    pts = [(ux + r * math.cos(a0 + sweep * i / n), uy + r * math.sin(a0 + sweep * i / n)) for i in range(1, n)]
    return [s] + pts + [e]


# ---- the board as plain data
segs = collections.defaultdict(list)   # net -> [(layer, width, start, end)], arcs as polylines
vias = collections.defaultdict(list)   # net -> [(x, y, radius)]
loose = collections.defaultdict(collections.Counter)
# Match geometric inputs, independent of whether the editor locked a segment.
specified = collections.Counter()
for line in (pathlib.Path(__file__).parent / "layout/core.routes").read_text().splitlines():
    if not line or line.startswith("#"):
        continue
    name, layer, width, *points = line.split()
    if layer != "via":
        specified[name, layer, *(round(float(v)*1e6) for v in (width, *points))] += 1
for t in b.GetTracks():
    net = t.GetNetname()
    if t.GetClass() != "PCB_VIA":
        key = (net, b.GetLayerName(t.GetLayer()), t.GetWidth(), *t.GetStart(), *t.GetEnd())
        if specified[key] > 0 and t.GetClass() == "PCB_TRACK":
            specified[key] -= 1
        else:
            loose[net][b.GetLayerName(t.GetLayer())] += t.GetLength() * MM
    if t.GetClass() == "PCB_VIA":
        p = xy(t.GetPosition())
        vias[net].append((p[0], p[1], t.GetWidth(pcbnew.F_Cu) * MM / 2))
        continue
    pts = [xy(t.GetStart()), xy(t.GetEnd())]
    if t.GetClass() == "PCB_ARC":
        pts = arc_points(pts[0], xy(t.GetMid()), pts[1])
        assert abs(sum(dist(p, q) for p, q in zip(pts, pts[1:])) - t.GetLength() * MM) < 0.002 + 0.001 * t.GetLength() * MM
    for a, c in zip(pts, pts[1:]):
        segs[net].append((b.GetLayerName(t.GetLayer()), t.GetWidth() * MM, a, c))

PAD = {}                               # "REF.NUM" -> pad
pads = collections.defaultdict(list)   # net -> ["REF.NUM"]
for f in b.GetFootprints():
    for p in f.Pads():
        name = f"{f.GetReference()}.{p.GetNumber()}"
        PAD.setdefault(name, p)
        pads[p.GetNetname()].append(name)

zones = collections.defaultdict(list)  # layer -> [(net, filled polygons)]
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    for l in z.GetLayerSet().CuStack():
        ps = z.GetFilledPolysList(l)
        ps.BuildBBoxCaches()
        zones[b.GetLayerName(l)].append((z.GetNetname(), ps))


def zone_at(lay, p):
    for net, ps in zones[lay]:
        if ps.Contains(V(p), -1, 0, True):
            return net
    return None


def pad_of(ref, net):
    return next((n for n in pads[net] if n.split(".")[0] == ref), None)


def bridge(a, z):
    """The two-pad part between nets a and z: (ref, pad on a, pad on z), or None."""
    for f in b.GetFootprints():
        # Solder-paste apertures on KiCad 10 passives have no copper.
        ps = [p for p in f.Pads() if p.GetLayerSet().CuStack()]
        if len(ps) == 2 and {p.GetNetname() for p in ps} == {a, z}:
            ref = f.GetReference()
            pa = next(p for p in ps if p.GetNetname() == a)
            pz = next(p for p in ps if p.GetNetname() == z)
            return ref, f"{ref}.{pa.GetNumber()}", f"{ref}.{pz.GetNumber()}"
    return None


def pos(name):
    return xy(PAD[name].GetPosition())


def track_len(net):
    return sum(dist(a, c) for _, _, a, c in segs[net])


# ---- pin-to-pin paths
graphs = {}


def graph(net):
    """Copper graph of a net: pads, vias and track pieces, joined where their copper touches."""
    if net in graphs:
        return graphs[net]
    S = segs[net]
    g = collections.defaultdict(list)
    cuts = [{0.0: a, 1.0: c} for _, _, a, c in S]

    def key(lay, p):
        return (lay, round(p[0], 4), round(p[1], 4))

    def link(u, v, d):
        if u != v:     # 1e-6: on a tie the path follows the track, not a jump across pad or via copper
            g[u].append((v, d + 1e-6, None))
            g[v].append((u, d + 1e-6, None))

    def touch(u, q, lay, hit, through):
        """Join item u (centre q) to the track ends on lay that lie on its copper; through=True also
        to a track that crosses its centre without ending there."""
        for i, (l, w, a, c) in enumerate(S):
            if l != lay:
                continue
            for e in (a, c):
                if hit(e):
                    link(u, key(lay, e), dist(q, e))
            d, t, p = pt_seg(q, a, c)
            if through and 0 < t < 1 and d <= w / 2 and hit(p):
                cuts[i][t] = p
                link(u, key(lay, p), d)

    for l, _, a, c in S:               # a track end on the copper of another track
        for e in (a, c):
            for i, (l2, w2, a2, c2) in enumerate(S):
                if l2 != l:
                    continue
                d, t, p = pt_seg(e, a2, c2)
                if d <= w2 / 2 + 1e-5:     # 1e-5: the router leaves ends a nanometre off
                    if 0 < t < 1:
                        cuts[i][t] = p
                    link(key(l, e), key(l, p), d)
    for name in pads[net]:
        pad, q, u = PAD[name], pos(name), ("P", name)
        g.setdefault(u, [])
        for l in pad.GetLayerSet().CuStack():
            lay = b.GetLayerName(l)
            touch(u, q, lay, lambda e, pad=pad, l=l: pad.HitTest(V(e), 0, l), True)
    for i, (x, y, r) in enumerate(vias[net]):
        u = ("V", i)
        for lay in LID:
            touch(u, (x, y), lay, lambda e, x=x, y=y, r=r: dist(e, (x, y)) <= r + 1e-6, False)
        for name in pads[net]:
            if any(PAD[name].HitTest(V((x, y)), int(r / MM), l) for l in PAD[name].GetLayerSet().CuStack()):
                link(u, ("P", name), dist((x, y), pos(name)))
    for i, (l, w, a, c) in enumerate(S):
        ts = sorted(cuts[i])
        for t1, t2 in zip(ts, ts[1:]):
            u, v, d = key(l, cuts[i][t1]), key(l, cuts[i][t2]), (t2 - t1) * dist(a, c)
            g[u].append((v, d, (l, w)))
            g[v].append((u, d, (l, w)))
    graphs[net] = g
    return g


def route(net, A, B, layers=None):
    """Shortest track path from pad A to pad B: {len, steps: [(from, to, mm, (layer, width) or None)]}."""
    if A is None or B is None:
        return None
    g = graph(net)
    s, z = ("P", A), ("P", B)
    best, prev, h, n = {s: 0.0}, {}, [(0.0, 0, s)], 0
    while h:
        d, _, u = heapq.heappop(h)
        if u == z:
            break
        if d > best[u]:
            continue
        for v, w, info in g[u]:
            if layers is not None and v[0] not in ("P", "V") and v[0] not in layers:
                continue
            if d + w < best.get(v, 1e18):
                best[v], prev[v] = d + w, (u, w, info)
                n += 1
                heapq.heappush(h, (d + w, n, v))
    if z not in best:
        return None
    steps, v = [], z
    while v != s:
        u, w, info = prev[v]
        steps.append((u, v, w, info))
        v = u
    steps.reverse()
    layers, widths = collections.Counter(), collections.Counter()
    for _, _, w, info in steps:
        if info:
            layers[info[0]] += w
            widths[round(info[1], 4)] += w
    return {"len": best[z], "steps": steps, "layers": layers, "widths": widths, "track": sum(layers.values())}


def samples(r):
    """(point, layer, width, mm) along the track of a path, leaving out ENTRY mm next to every pad on it."""
    s, at_pad = 0.0, []
    for u, v, w, _ in r["steps"]:
        if u[0] == "P":
            at_pad.append(s)
        s += w
    at_pad.append(s)
    s = 0.0
    for u, v, w, info in r["steps"]:
        if info and w > 0:
            n = max(1, math.ceil(w / STEP))
            for k in range(n):
                sk = s + (k + 0.5) * w / n
                if all(abs(sk - sp) >= ENTRY for sp in at_pad):
                    f = (k + 0.5) / n
                    yield (u[1] + f * (v[1] - u[1]), u[2] + f * (v[2] - u[2])), info[0], info[1], w / n
        s += w


def geometry(r, partner, width, gap):
    """Shares of the path's length (pad entries left out) at the right width, side by side with partner,
    and at the right gap to partner. width and gap are those of the outer layers: on INNER their counterparts count."""
    tot = ok_w = side = ok_g = 0.0
    other = collections.defaultdict(list)
    for s in segs[partner] if partner else []:
        other[s[0]].append(s)
    for p, lay, w, dl in samples(r):
        tot += dl
        ok_w += dl * (abs(w - (W_IN[width] if lay == INNER else width)) <= TOL)
        if other[lay]:
            e = min(pt_seg(p, s[2], s[3])[0] - (w + s[1]) / 2 for s in other[lay])
            side += dl * (e <= SIDE)
            ok_g += dl * (abs(e - (GAP_IN if lay == INNER else gap)) <= TOL)
    if tot == 0:
        return 1.0, 1.0, 1.0
    return ok_w / tot, side / tot, ok_g / tot


def between_pads(r, A, Z):
    """mm of a path's tracks outside the copper of its end pads A and Z: the PDN study's "copper from the pin's pad to
    the capacitor's pad" (its table D). Steps across pad or via copper have no track and count nothing."""
    ends, tot = (PAD[A], PAD[Z]), 0.0
    for u, v, w, info in r["steps"]:
        if not info or w <= 0:
            continue
        lid, n = LID[info[0]], max(1, math.ceil(w / 0.01))
        for k in range(n):
            f = (k + 0.5) / n
            p = (u[1] + f * (v[1] - u[1]), u[2] + f * (v[2] - u[2]))
            if not any(q.IsOnLayer(lid) and q.HitTest(V(p), 0, lid) for q in ends):
                tot += w / n
    return tot


def via_count(r):
    """Vias on a path."""
    return len({n for u, v, _, _ in r["steps"] for n in (u, v) if n[0] == "V"})


def reach(net, A):
    """mm of copper from pad A to every node of the net's graph (tracks, vias, pads; zones not counted)."""
    g, best, h, n = graph(net), {("P", A): 0.0}, [(0.0, 0, ("P", A))], 0
    while h:
        d, _, u = heapq.heappop(h)
        if d > best[u]:
            continue
        for v, w, _ in g[u]:
            if d + w < best.get(v, 1e18):
                best[v] = d + w
                n += 1
                heapq.heappush(h, (d + w, n, v))
    return best


crossed = {}


def via_reach(net, A):
    """{via index: mm of copper from pad A} for the net's vias that touch one of its zones on an inner layer. A track
    that runs over a via without ending there joins it as well (graph() joins vias at track ends only)."""
    if net not in crossed:
        inner = [l for l in LID if l not in ("F.Cu", "B.Cu")]
        on = [any(n == net and ps.Collide(V((x, y)), int(r / MM)) for l in inner for n, ps in zones[l]) for x, y, r in vias[net]]
        crossed[net] = (on, [(i, l, a, c, q) for l, w, a, c in segs[net] for i, (x, y, r) in enumerate(vias[net])
                             for d, t, q in [pt_seg((x, y), a, c)] if d <= w / 2 and 0 <= t <= 1])
    on, cross = crossed[net]
    ra = reach(net, A)
    got = {u[1]: d for u, d in ra.items() if u[0] == "V"}
    for i, l, a, c, q in cross:
        for e in (a, c):
            d0 = ra.get((l, round(e[0], 4), round(e[1], 4)))
            if d0 is not None and d0 + dist(e, q) < got.get(i, 1e18):
                got[i] = d0 + dist(e, q)
    return {i: d for i, d in got.items() if on[i]}


def plane_path(net, A, Z):
    """mm from pad A to pad Z when only a zone of the net on an inner layer joins them: A's copper to one of its vias
    on that zone, straight across to one of Z's, Z's copper (two vias). None if there is no such pair of vias."""
    va, vz = via_reach(net, A), via_reach(net, Z)
    return min((da + dist(vias[net][i][:2], vias[net][j][:2]) + dz for i, da in va.items() for j, dz in vz.items()), default=None)


def first_clamp(rid, nets, refs, judge):
    """E4 and U4: copper from each net's pad on P1 to the nearest pad of a clamp in refs on that net, and the vias."""
    gone = [r for r in refs if not b.FindFootprintByReference(r)]
    for net in nets:
        start, best = pad_of("P1", net), None
        for z in (n for n in pads[net] if n.split(".")[0] in refs):
            r = route(net, start, z)
            if r and (best is None or r["len"] < best[1]["len"]):
                best = (z, r)
        note = f" ({', '.join(gone)}: part not on this board)" if gone else ""
        if best is None:
            rule("FAIL" if judge else "INFO", rid, net, f"{net} {start} to its first clamp", "no clamp joined by tracks" + note,
                 f"{CLAMP_MAX} mm, no via before the clamp", PRJ + " judgement")
            continue
        z, r = best
        nv = via_count(r)
        ok = r["len"] <= CLAMP_MAX + TOL and nv == 0
        rule(("PASS" if ok else "FAIL") if judge else "INFO", rid, net, f"{net} {start} to its first clamp",
             f"{z}, {r['len']:.2f} mm of copper, {nv} via" + "s" * (nv != 1) + note,
             f"{CLAMP_MAX} mm, no via before the clamp" + ("" if judge else " (judged for E4; INFO here)"),
             PRJ + " judgement: owner's item 4 of 2026-12-14, the clamps at the contacts")


# ---- report
out = []
counts = collections.Counter()


def say(text=""):
    for line in text.split("\n"):
        out.extend(textwrap.wrap(line, 150, subsequent_indent=" " * 16, break_on_hyphens=False, break_long_words=False) or [""])


def rule(verdict, rid, net, what, measured, limit=None, source=None, info=False, reviewed=False):
    """One rule line. info=True turns the verdict into INFO (for a group whose connector is not fitted)."""
    if info and verdict != "INFO":
        measured += f" (connector not fitted; would be {verdict})"
        verdict = "INFO"
    reason = EXCEPTIONS.get((rid, net)) if reviewed else None
    if verdict == "FAIL" and reason:
        verdict, measured = "EXCEPTION", f"{measured} [exception: {reason}]"
    counts[verdict] += 1
    tail = ", ".join(x for x in (f"limit {limit}" if limit else "", f"source {source}" if source else "") if x)
    say(f"{verdict:<9} {rid:<3} {what}: {measured}" + (f" ({tail})" if tail else ""))


def mil(mm):
    return f"{mm:.2f} mm / {mm / MIL:.0f} mil"


def table(rows):
    say(f"  {'net':<24} {'path':<24} {'mm':>7} {'mil':>6}  {'layers on path (mm)':<26} {'vias':>4}  widths on path (mm)")
    for net, label, r in rows:
        if r is None:
            say(f"  {net:<24} {label:<24} {'not joined by tracks':>14}")
            continue
        lays = " ".join(f"{l.split('.')[0]} {v:.1f}" for l, v in sorted(r["layers"].items()))
        ws = " ".join(f"{w:.4f}" for w, _ in r["widths"].most_common(4))
        say(f"  {net:<24} {label:<24} {r['len']:7.2f} {r['len'] / MIL:6.0f}  {lays:<26} {len(vias[net]):4d}  {ws}")


def joined(rid, net, label, r, info=False):
    if r is None:
        rule("FAIL", rid, net, f"{net} {label}", "pads not joined by tracks", info=info)
    return r is not None


def width_rule(rid, net, r, partner, width, gap, source, info=False):
    if r is None:
        return
    w, side, g = geometry(r, partner, width, gap)
    rule("PASS" if w >= 0.9 else "FAIL", rid, net, f"{net} width and gap",
         f"{100 * w:.0f} % at width, {100 * side:.0f} % side by side, {100 * g:.0f} % at gap",
         f">= 90 % at {width} mm +/-{TOL}, gap {gap} mm ({W_IN[width]} and {GAP_IN} mm on {INNER})", source, info)


def pair_skew(rid, net, ra, rb, limit_mil, source, info=False):
    if ra is None or rb is None:
        rule("FAIL", rid, net, f"{net} length difference", "no path", f"{limit_mil} mil", source, info)
        return
    d = abs(ra["len"] - rb["len"]) / MIL
    v = "INFO" if limit_mil is None else ("PASS" if d <= limit_mil else "FAIL")
    rule(v, rid, net, f"{net} length difference", f"{d:.0f} mil",
         f"{limit_mil} mil" if limit_mil is not None else None, source, info)


def spacing_rule(nets, pairs, others, info=False):
    """D5: edge gap from each line to the other pairs (2W) and to the other fast nets (3W)."""
    for net in nets:
        mine = next(p for p in pairs if net in p)
        worst = {}
        for kind, group, limit in (("pair", [n for p in pairs if p != mine for n in p], 2 * W100),
                                   ("fast", others, 3 * W100)):
            best = None
            for s in segs[net]:
                for o in group:
                    for t in segs[o]:
                        if t[0] == s[0]:
                            e = seg_gap(s, t)
                            if best is None or e < best[0]:
                                best = (e, o, s[0], s[2])
            worst[kind] = (best, limit)
        bad = any(bst and bst[0] < lim for bst, lim in worst.values())
        txt = "; ".join(f"to {'other pairs' if k == 'pair' else 'other fast nets'} "
                        + (f"{bst[0]:.3f} mm ({bst[1]} on {bst[2]} near {bst[3][0]:.2f},{bst[3][1]:.2f})" if bst else "none")
                        for k, (bst, lim) in worst.items())
        rule("FAIL" if bad else "PASS", "D5", net, f"{net} spacing", txt,
             f"{2 * W100:.3f} mm to other pairs, {3 * W100:.3f} mm to other fast nets", ESP, info)


RMII[:] = [n for n in RMII if n in pads]       # only the nets on the board
# fast nets: DSI, USB, SDIO (both legs), crystal, RMII, Ethernet pairs
SDIO_R = {n: bridge(n, "/wifi/" + n[1:] + "_C5") for n in SDIO}
C5 = {n: "/wifi/" + n[1:] + "_C5" for n in SDIO}
FAST_OF = {"dsi": [n for p in DSI for n in p], "usb": [n for p in USB for n in p], "eth": [n for p in ETH for n in p],
           "sdio": SDIO + list(C5.values()), "crystal": XTAL, "rmii": RMII}
FAST = FAST_OF["dsi"] + FAST_OF["usb"] + FAST_OF["eth"] + FAST_OF["sdio"] + XTAL + RMII
STRICT = set(n for p in DSI + USB for n in p) | set(SDIO) | set(C5.values())   # reference must be GND


def missing(refs=(), pins=(), on=(), parts=()):
    """What a block needs that is not on the board: parts, pads "REF.NUM", (ref, net) pads, (net, net) series parts."""
    gone = [r for r in refs if not b.FindFootprintByReference(r)]
    gone += [p for p in pins if p not in PAD and p.split(".")[0] not in gone]
    gone += [f"{r} pad on {n}" for r, n in on if r not in gone and pad_of(r, n) is None]
    gone += [f"part between {a} and {z}" for a, z in parts if bridge(a, z) is None]
    return gone


def general(fast):
    for rid, lays, nets, src in (("G1", GND_PLANES, None, ESP + ' "Layer 2 (GND): No signal traces here"'),
                                 ("G3", (SUPPLY,), set(fast), PRJ + " (the supply plane carries no fast track)")):
        on = collections.Counter()
        for net, ss in segs.items():
            if nets is None or net in nets:
                for l, _, a, c in ss:
                    if l in lays:
                        on[net] += dist(a, c)
        what = ("tracks on " if rid == "G1" else "fast-net tracks on ") + ", ".join(lays)
        rule("FAIL" if on else "PASS", rid, "*", what,
             f"{sum(on.values()):.1f} mm on {len(on)} nets" + (": " + ", ".join(f"{n} {v:.1f}" for n, v in on.most_common()) if on else ""),
             "0 mm", src)

    # G6: the inner signal layer is for the scripted lines: nothing of the router's there (tools/pcb.py outer_only),
    # and which other nets the scripts put there and how near a fast line they come
    stray = {n: c[INNER] for n, c in loose.items() if c[INNER] > 0}
    rule("FAIL" if stray else "PASS", "G6", "*", f"unlisted tracks on {INNER}",
         ", ".join(f"{n} {v:.1f} mm" for n, v in sorted(stray.items())) or "none", "none",
         "project: the inner signal layer between the ground planes is kept for the scripted lines")
    # G7: the router adds only the last step into a pad to a scripted fast net; a second run of the whole net
    # (as when a net class is kept off the layer its locked copper is on) shows here
    added = {n: sum(loose[n].values()) for n in fast if sum(loose[n].values()) > 1.0}
    rule("FAIL" if added else "PASS", "G7", "*", "unlisted copper on a fast net",
         ", ".join(f"{n} {v:.1f} mm" for n, v in sorted(added.items())) or
         f"at most {max((sum(loose[n].values()) for n in fast), default=0):.2f} mm on a net", "1.0 mm a net",
         "project: the fast nets are drawn by script and locked")
    mine = [(n, t) for n in fast for t in segs[n] if t[0] == INNER]
    rows = []
    for net, ss in segs.items():
        other = [t for t in ss if t[0] == INNER]
        if net not in fast and net != "GND" and other:
            e, n = min(((seg_gap(t, m), n) for t in other for n, m in mine), default=(None, None))
            rows.append(f"{net} {sum(dist(t[2], t[3]) for t in other):.1f} mm" + (f" ({e:.2f} mm from {n})" if n else ""))
    if mine:
        rule("INFO", "G6", "*", f"other scripted nets on {INNER}, nearest fast line there", "; ".join(sorted(rows)) or "none")

    for lay in GND_PLANES:
        gnd1 = pcbnew.SHAPE_POLY_SET()
        for net, ps in zones[lay]:
            if net == "GND":
                gnd1.BooleanAdd(ps)
        areas = sorted((abs(gnd1.Outline(i).Area()) * MM * MM for i in range(gnd1.OutlineCount())), reverse=True)
        rule("PASS" if len(areas) == 1 else "FAIL", "G2", "*", f"GND zone on {lay}",
             f"{len(areas)} piece" + "s" * (len(areas) != 1) + (", mm2: " + ", ".join(f"{a:.1f}" for a in areas) if len(areas) > 1 else ""),
             "1 piece", "brief: ground reference without a break")

    gnd_vias = vias["GND"]
    for net in fast:
        far = [(x, y) for x, y, _ in vias[net]
               if min((dist((x, y), (gx, gy)) for gx, gy, _ in gnd_vias), default=1e9) > 1.0]
        if far or vias[net]:
            rule("FAIL" if far else "PASS", "G4", net, f"{net} GND via at each via",
                 f"{len(far)} of {len(vias[net])} vias without one" + (": " + " ".join(f"({x:.2f},{y:.2f})" for x, y in far) if far else ""),
                 "1.0 mm", ESP + ", 1.0 mm " + PRJ)
    for net in fast:
        reference(net)
    back = sorted(f.GetReference() + (" (DNP)" if f.IsDNP() else "") for f in b.GetFootprints()
                  if f.IsFlipped() and len(f.Pads()) and f.GetReference() not in BACK)
    rule("FAIL" if back else "PASS", "G8", "*", "parts on the back other than " + ", ".join(sorted(BACK)),
         ", ".join(back) or "none", "none", PRJ + ": owner's ruling of 2026-12-14")


def own_copper(net, lay, p):
    """True where p lies on a pad or via of the net itself: there the signal runs on that copper."""
    return (any(dist(p, (x, y)) <= r for x, y, r in vias[net])
            or any(PAD[n].HitTest(V(p), 0, LID[lay]) for n in pads[net] if PAD[n].IsOnLayer(LID[lay])))


def reference(net):
    """G5 for one net."""
    under, runs = collections.Counter(), []    # runs: [mm, start key, end key, where]
    for lay, w, a, c in segs[net]:
        if lay not in REF:
            continue
        L = dist(a, c)
        n = max(1, math.ceil(L / STEP))
        cur = None
        for k in range(n):
            f = (k + 0.5) / n
            p = (a[0] + f * (c[0] - a[0]), a[1] + f * (c[1] - a[1]))
            if own_copper(net, lay, p):
                cur = None
                continue
            z = zone_at(REF[lay], p)
            under[(lay, z or "no copper")] += L / n
            if z is None:
                if cur is None:
                    cur = [0.0, (lay, round(a[0], 3), round(a[1], 3)) if k == 0 else None, None, p]
                    runs.append(cur)
                cur[0] += L / n
                if k == n - 1:
                    cur[2] = (lay, round(c[0], 3), round(c[1], 3))
            else:
                cur = None
    # a run that reaches a track end goes on in the track that starts there
    by_key = collections.defaultdict(list)
    for i, r in enumerate(runs):
        for k in r[1:3]:
            if k:
                by_key[k].append(i)
    seen, merged = set(), []
    for i in range(len(runs)):
        if i in seen:
            continue
        stack, tot = [i], 0.0
        seen.add(i)
        while stack:
            j = stack.pop()
            tot += runs[j][0]
            for k in runs[j][1:3]:
                for m in by_key.get(k, []):
                    if m not in seen:
                        seen.add(m)
                        stack.append(m)
        merged.append((tot, runs[i][3]))
    long = [m for m in merged if m[0] > VOID]
    short = sum(m[0] for m in merged if m[0] <= VOID)
    wrong = {k: v for k, v in under.items() if k[1] not in ("GND", "no copper")}
    bad = bool(long) or (net in STRICT and bool(wrong))
    txt = ", ".join(f"{l.split('.')[0]} over {z} {v:.1f}" for (l, z), v in sorted(under.items()))
    if long:
        txt += "; gaps over 0.5 mm: " + " ".join(f"{m[0]:.2f} mm at ({m[1][0]:.2f},{m[1][1]:.2f})" for m in long)
    rule("FAIL" if bad else "PASS", "G5", net, f"{net} reference copper (mm)", txt or "no outer-layer track",
         "gap 0.5 mm" + ("; GND only" if net in STRICT else ""), ESP + ", brief")
    if short:
        rule("INFO", "G5", net, f"{net} short gaps (antipads next to vias)", f"{short:.2f} mm in all")


def mipi(pairs, conn, info):
    R = {n: route(n, pad_of("U1", n), pad_of(conn, n)) for p in pairs for n in p}
    table([(n, f"{pad_of('U1', n)} to {pad_of(conn, n)}", R[n]) for p in pairs for n in p])
    for p in pairs:
        for n in p:
            if joined("C", n, "U1 to " + conn, R[n], info):
                width_rule("D1", n, R[n], p[1] if n == p[0] else p[0], W100, GAP, FAB, info)
    for p in pairs:
        pair_skew("D2", p[0][:-2], R[p[0]], R[p[1]], 10, ESP, info)
    means = {p[0][:-2]: (R[p[0]]["len"] + R[p[1]]["len"]) / 2 for p in pairs if R[p[0]] and R[p[1]]}
    if len(means) == len(pairs):
        spread = (max(means.values()) - min(means.values())) / MIL
        rule("PASS" if spread <= 30 else "FAIL", "D3", "*", "difference between pairs",
             f"{spread:.0f} mil (" + ", ".join(f"{k} {v / MIL:.0f}" for k, v in means.items()) + " mil)", "30 mil", ESP, info)
        ls = [R[n]["len"] for p in pairs for n in p]
        rule("INFO", "D3", "*", "spread over all six lines", f"{(max(ls) - min(ls)) / MIL:.0f} mil")
    else:
        rule("FAIL", "D3", "*", "difference between pairs", "not every line is joined", "30 mil", ESP, info)
    rule("INFO", "D4", "*", "vias per line", ", ".join(f"{n} {len(vias[n])}" for p in pairs for n in p))
    spacing_rule([n for p in pairs for n in p], pairs, [n for n in FAST if n not in {m for p in pairs for m in p}], info)


def usb():
    rs = {"/USBC_DP": bridge("/USBC_DP", "/misc/USB_LINK_DP"), "/USBC_DN": bridge("/USBC_DN", "/misc/USB_LINK_DN")}
    ends = {"/USBC_DP": (pad_of("U1", "/USBC_DP"), rs["/USBC_DP"][1]),
            "/USBC_DN": (pad_of("U1", "/USBC_DN"), rs["/USBC_DN"][1]),
            "/misc/USB_LINK_DP": (rs["/USBC_DP"][2], "U14.3"),
            "/misc/USB_LINK_DN": (rs["/USBC_DN"][2], "U14.5"),
            "/USBC_CONN_DP": ("U14.2", "J1.A6"),
            "/USBC_CONN_DN": ("U14.6", "J1.A7"),
            "/ACC_USB_DP": (pad_of("U1", "/ACC_USB_DP"), pad_of("P1", "/ACC_USB_DP")),
            "/ACC_USB_DN": (pad_of("U1", "/ACC_USB_DN"), pad_of("P1", "/ACC_USB_DN"))}
    R = {n: route(n, *ends[n]) for n in ends}
    table([(n, f"{ends[n][0]} to {ends[n][1]}", R[n]) for n in ends])
    for p in USB:
        for n in p:
            if joined("C", n, f"{ends[n][0]} to {ends[n][1]}", R[n]):
                width_rule("U1", n, R[n], p[1] if n == p[0] else p[0], W90, GAP, FAB)
    for p in USB:
        pair_skew("U2", p[0][:-3], R[p[0]], R[p[1]], 50, ESP + ' "equal lengths", 50 mil ' + PRJ)
    for p in USB:
        for n in p:
            stub = track_len(n) - (R[n]["track"] if R[n] else 0)
            rule("INFO", "U3", n, f"{n} vias and stubs", f"{len(vias[n])} vias, {stub:.2f} mm of track off the pin-to-pin path")
    first_clamp("U4", ["/ACC_USB_DP", "/ACC_USB_DN"], ["D603"], False)
    # Total drawn copper also counts the unused tongue branch. Trace both plug directions.
    for side in 'AB':
        lengths = []
        for suffix, switch, contact in [('P','2','6'),('N','6','7')]:
            parts = [R['/USBC_D'+suffix], R['/misc/USB_LINK_D'+suffix],
                     route('/USBC_CONN_D'+suffix,'U14.'+switch,'J1.'+side+contact)]
            if all(parts):
                lengths.append(sum(x['len'] for x in parts))
        if len(lengths)!=2:
            rule('FAIL','U5',side,'service USB '+side,'incomplete path')
        else:
            delta=abs(lengths[0]-lengths[1])
            rule('PASS' if delta <= 50*MIL else 'FAIL','U5',side,'service USB '+side,
                 f'pad centre paths {lengths[0]:.3f}/{lengths[1]:.3f} mm, skew {delta/MIL:.1f} mil, '
                 'excludes package delay and series components','50 mil','project, evaluate both plug directions')



def sdio():
    R, whole = {}, {}
    rows = []
    for n in SDIO:
        r = SDIO_R[n]
        R[n] = route(n, pad_of("U1", n), r[1])
        R[C5[n]] = route(C5[n], r[2], pad_of("U2", C5[n]))
        rows += [(n, f"{pad_of('U1', n)} to {r[1]}", R[n]), (C5[n], f"{r[2]} to {pad_of('U2', C5[n])}", R[C5[n]])]
        whole[n] = R[n]["len"] + R[C5[n]]["len"] if R[n] and R[C5[n]] else None
    table(rows)
    for n in SDIO:
        if whole[n] is not None:
            say(f"  {n:<24} {'whole run':<24} {whole[n]:7.2f} {whole[n] / MIL:6.0f}")
    for n in SDIO:
        for m in (n, C5[n]):
            if joined("C", m, "leg", R[m]):
                w, _, _ = geometry(R[m], None, W50, 0)
                rule("PASS" if w >= 0.9 else "FAIL", "S1", m, f"{m} width", f"{100 * w:.0f} % at width",
                     f">= 90 % at {W50} mm +/-{TOL} ({W_IN[W50]} mm on {INNER})", FAB)
    clk = whole["/SDIO_CLK"]
    for n in SDIO[1:]:
        if clk is None or whole[n] is None:
            rule("FAIL", "S2", n, f"{n} against the clock", "no path", "+/-50 mil", ESP)
        else:
            d = (whole[n] - clk) / MIL
            rule("PASS" if abs(d) <= 50 else "FAIL", "S2", n, f"{n} against the clock", f"{d:+.0f} mil", "+/-50 mil", ESP)
    for n in SDIO:
        if whole[n] is not None:
            rule("PASS" if whole[n] / MIL <= 2000 else "WARN", "S3", n, f"{n} whole run", f"{whole[n] / MIL:.0f} mil",
                 "2000 mil (ideally)", ESP)
    # S4: no change of layer, or (inner signal layer) every line once down to the inner layer and once up again
    ks = {n: len(vias[n]) + len(vias[C5[n]]) for n in SDIO}
    for n in SDIO:
        inner = sum(R[m]["layers"].get(INNER, 0.0) for m in (n, C5[n]) if R[m])
        rule("PASS" if ks[n] in (0, 2) and len(set(ks.values())) == 1 else "FAIL", "S4", n, f"{n} vias, both legs",
             f"{ks[n]}, {inner:.1f} mm on {INNER}", "0, or 2 on every line (down to the inner layer and up)",
             ESP + ' "do not cross layers"; for multi-layer boards "route SDIO traces to an inner layer through vias"')
    clock_guard([R["/SDIO_CLK"], R[C5["/SDIO_CLK"]]])


def clock_guard(paths, reach=0.3):
    """S5: how much of the clock's track has GND copper on the same layer within `reach` mm of its edge, on both
    sides and on one (pad entries left out). Espressif recommends ground copper round the clock; it gives no figure."""
    pts = [((u[1], u[2]), (v[1], v[2]), w, info) for r in paths if r for u, v, w, info in r["steps"] if info and w > 0]
    if not pts:
        return
    xs = [c for a, b, _, _ in pts for c in (a[0], b[0])]
    ys = [c for a, b, _, _ in pts for c in (a[1], b[1])]
    box = (min(xs) - 1, min(ys) - 1, max(xs) + 1, max(ys) + 1)
    inside = lambda p: box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]
    g_segs = [s for s in segs["GND"] if inside(s[2]) or inside(s[3])]
    g_vias = [v for v in vias["GND"] if inside(v[:2])]
    g_pads = [PAD[n] for n in pads["GND"] if inside(xy(PAD[n].GetPosition()))]

    def to_seg(p, a, c):
        dx, dy = c[0] - a[0], c[1] - a[1]
        f = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
        return dist(p, (a[0] + f * dx, a[1] + f * dy))

    def gnd(lay, p):
        return (zone_at(lay, p) == "GND" or any(dist(p, v[:2]) <= v[2] for v in g_vias)
                or any(l == lay and to_seg(p, a, c) <= w / 2 for l, w, a, c in g_segs)
                or any(q.IsOnLayer(LID[lay]) and q.HitTest(V(p), 0, LID[lay]) for q in g_pads))

    tot, both, one, gaps = 0.0, 0.0, 0.0, []
    for a, c, L, (lay, w) in pts:
        n = max(1, math.ceil(L / STEP))
        ux, uy = (c[0] - a[0]) / L, (c[1] - a[1]) / L
        for k in range(n):
            f = (k + 0.5) / n
            p = (a[0] + f * (c[0] - a[0]), a[1] + f * (c[1] - a[1]))
            if any(q.HitTest(V(p), int(ENTRY / MM), LID[lay]) for q in (PAD[x] for x in pads["/SDIO_CLK"] + pads[C5["/SDIO_CLK"]])):
                continue
            side = [any(gnd(lay, (p[0] + s * -uy * d, p[1] + s * ux * d)) for d in (w / 2 + 0.12, w / 2 + 0.2, w / 2 + reach))
                    for s in (1, -1)]
            tot += L / n
            both += L / n if all(side) else 0
            one += L / n if any(side) and not all(side) else 0
            if not all(side):
                gaps.append((p, L / n))
    runs = []                   # stretches without GND on both sides: [mm, first point, last point]
    for p, l in gaps:
        if runs and dist(runs[-1][2], p) < 0.2:
            runs[-1][0] += l
            runs[-1][2] = p
        else:
            runs.append([l, p, p])
    where = "; ".join(f"{m:.1f} mm from ({a[0]:.1f},{a[1]:.1f}) to ({c[0]:.1f},{c[1]:.1f})" for m, a, c in runs if m >= 0.3)
    rule("INFO", "S5", "/SDIO_CLK", "ground copper beside the clock",
         f"both sides {100 * both / tot:.0f} %, one side {100 * one / tot:.0f} %, none {100 * (tot - both - one) / tot:.0f} % "
         f"of {tot:.1f} mm (GND on the same layer within {reach} mm of the edge, pad entries left out)"
         + (f"; not on both sides: {where}" if where else ""), "", ESP + ' "surround the SDIO_CLK trace with ground copper"')


def crystal():
    xr = {"/p4-core/XTAL_P": bridge("/p4-core/XTAL_P", "/p4-core/XTAL_P_X"),
          "/p4-core/XTAL_N": bridge("/p4-core/XTAL_N", "/p4-core/XTAL_N_X")}
    ends = {}
    for n, r in xr.items():
        ends[n] = (pad_of("U1", n), r[1])
        ends[n + "_X"] = (r[2], pad_of("Y1", n + "_X"))
    R = {n: route(n, *ends[n]) for n in XTAL}
    table([(n, f"{ends[n][0]} to {ends[n][1]}", R[n]) for n in XTAL])
    for n in XTAL:
        joined("C", n, f"{ends[n][0]} to {ends[n][1]}", R[n])
        rule("PASS" if not vias[n] else "FAIL", "X1", n, f"{n} vias", str(len(vias[n])), "0", ESP)
    y1 = b.FindFootprintByReference("Y1")
    for u in ("U1.99", "U1.100"):
        ub = PAD[u].GetBoundingBox()
        d = min(math.hypot(max(0, ub.GetLeft() - yb.GetRight(), yb.GetLeft() - ub.GetRight()),
                           max(0, ub.GetTop() - yb.GetBottom(), yb.GetTop() - ub.GetBottom())) * MM
                for yb in (p.GetBoundingBox() for p in y1.Pads()))
        rule("PASS" if d >= 4.5 else "FAIL", "X2", u, f"Y1 to {u}", f"{d:.2f} mm edge to edge", "4.5 mm", ESP)
    box = y1.GetCourtyard(pcbnew.F_CrtYd if y1.GetLayer() == pcbnew.F_Cu else pcbnew.B_CrtYd).BBox()
    inside = collections.Counter()
    for t in b.GetTracks():
        if t.GetNetname() not in set(XTAL) | {"GND"} and t.HitTest(box, False, 0):
            lays = "via" if t.GetClass() == "PCB_VIA" else b.GetLayerName(t.GetLayer())
            inside[f"{t.GetNetname()} {lays}"] += 1
    rule("PASS" if not inside else "FAIL", "X3", "*", "other nets in Y1's courtyard",
         ", ".join(f"{k} x{v}" for k, v in inside.items()) or "none", "none but GND", ESP)
    grid = [(box.GetLeft() * MM + (i + 0.5) * box.GetWidth() * MM / 40, box.GetTop() * MM + (j + 0.5) * box.GetHeight() * MM / 40)
            for i in range(40) for j in range(40)]
    filled = sum(zone_at("In1.Cu", p) == "GND" for p in grid) / len(grid)
    rule("PASS" if filled == 1 else "FAIL", "X3", "In1.Cu", "In1.Cu GND under Y1's courtyard", f"{100 * filled:.1f} % filled",
         "100 %", ESP)
    for n, r in xr.items():
        d = dist(pos(r[1]), pos(pad_of("U1", n)))
        rule("PASS" if d <= 3.0 else "FAIL", "X4", n, f"{r[0]} to {pad_of('U1', n)}", f"{d:.2f} mm centre to centre",
             "3.0 mm", ESP + ' "close to the chip side", 3.0 mm ' + PRJ)
    for n in XTAL:
        rule("INFO", "X5", n, f"{n} length", (mil(R[n]["len"]) if R[n] else "no path") + f", {track_len(n):.2f} mm of track in all")
    for ref, nets in (("Y1", XTAL), ("Y2", XTAL_Y2)):
        clearance(ref, [n for n in nets if n in pads])


def clearance(ref, nets):
    """X6: tracks and vias of other nets (GND excepted) near the copper (tracks, vias, pads) of a crystal's nets."""
    if not b.FindFootprintByReference(ref) or not nets:
        rule("INFO", "X6", "*", f"other-net copper near {ref}'s nets", "part not on this board")
        return
    mine = [t for t in b.GetTracks() if t.GetNetname() in nets]
    mine += [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() in nets]
    box = pcbnew.BOX2I(mine[0].GetBoundingBox().GetOrigin(), mine[0].GetBoundingBox().GetSize())
    for x in mine:
        box.Merge(x.GetBoundingBox())
    box.Inflate(int(1.0 / MM))
    yards = [f.GetCourtyard(pcbnew.F_CrtYd).BBox() for f in (b.FindFootprintByReference(r) for r in ("U1", "U7")) if f]
    near = {}
    for t in b.GetTracks():
        if t.GetNetname() in nets or t.GetNetname() == "GND" or not box.Intersects(t.GetBoundingBox()):
            continue
        is_via = t.GetClass() == "PCB_VIA"
        for x in mine:
            for l in LID.values():
                if not (t.IsOnLayer(l) and x.IsOnLayer(l)):
                    continue
                s1, s2 = t.GetEffectiveShape(l), x.GetEffectiveShape(l)
                if not s1.Collide(s2, int((CLEAR - TOL) / MM)):
                    continue
                lo, hi = 0.0, CLEAR
                for _ in range(16):
                    mid = (lo + hi) / 2
                    lo, hi = (lo, mid) if s1.Collide(s2, int(mid / MM)) else (mid, hi)
                if is_via:
                    at = xy(t.GetPosition())
                elif x.GetClass() in ("PCB_VIA", "PAD"):
                    at = pt_seg(xy(x.GetPosition()), xy(t.GetStart()), xy(t.GetEnd()))[2]
                else:       # the point of t nearest to track x: an end of t, or an end of x projected onto t
                    ta, tc, xa, xc = xy(t.GetStart()), xy(t.GetEnd()), xy(x.GetStart()), xy(x.GetEnd())
                    at = min([ta, tc, pt_seg(xa, ta, tc)[2], pt_seg(xc, ta, tc)[2]], key=lambda q: pt_seg(q, xa, xc)[0])
                fan = not is_via and any(y.Contains(V(at)) for y in yards)
                what = ("via" if is_via else f"track on {b.GetLayerName(l)}")
                other = x.GetNetname() if x.GetClass() != "PAD" else f"{x.GetParentFootprint().GetReference()}.{x.GetNumber()}"
                key = (t.GetNetname(), what, x.GetNetname(), fan)
                if key not in near or hi < near[key][0]:
                    near[key] = (hi, fan, f"{t.GetNetname()} {what} {hi:.3f} mm from {other} at ({at[0]:.2f},{at[1]:.2f})")
    bad = sorted(v for v in near.values() if not v[1])
    fan = sorted(v for v in near.values() if v[1])
    rule("FAIL" if bad else "PASS", "X6", "*", f"other-net tracks and vias near {ref}'s nets",
         "; ".join(v[2] for v in bad) or "none", f"{CLEAR} mm, GND excepted",
         PRJ + " judgement (crystal study of 2026-12-14); " + ESP + ' "as far away from the clock trace as possible" (HDG p.25)')
    if fan:
        rule("INFO", "X6", "*", f"other-net tracks near {ref}'s nets inside U1's or U7's courtyard (the neighbouring pins)",
             "; ".join(v[2] for v in fan))


def longest(net):
    """Path of a net from its U1 pad (else U7, else its first pad) to the farthest pad that is not a test point."""
    ps = [n for n in pads[net] if not n.startswith("TP")]
    a = next((n for n in ps if n.startswith("U1.")), next((n for n in ps if n.startswith("U7.")), ps[0] if ps else None))
    best = (a, None, None)
    for z in ps:
        r = route(net, a, z) if z != a else None
        if r and (best[2] is None or r["len"] > best[2]["len"]):
            best = (a, z, r)
    return best


def rmii():
    r506 = bridge("/ethernet/PHY_CLKO", "/RMII_REF_CLK")
    rows = []
    for n in RMII:
        a, z, r = longest(n)
        rows.append((n, f"{a} to {z}" if r else "not joined", r))
    table(rows)
    mac = route("/RMII_REF_CLK", r506[2], "U1.93")
    phy = route("/RMII_REF_CLK", r506[2], "U7.10")
    lp = phy["len"] if phy else None
    if mac and lp is not None:
        d = abs(lp - mac["len"]) / MIL
        rule("PASS" if d <= 200 else "FAIL", "R1", "/RMII_REF_CLK", "clock to the PHY against clock to the MAC",
             f"{r506[2]} to U1.93 {mil(mac['len'])}, {r506[2]} to U7.10"
             + f" {mil(lp)}, difference {d:.0f} mil", "200 mil", PHY + ' "as long as", 200 mil ' + PRJ)
    else:
        rule("FAIL", "R1", "/RMII_REF_CLK", "clock to the PHY against clock to the MAC", "a clock path is not joined by tracks",
             "200 mil", PHY)
    for n, _, r in rows:
        rule("INFO", "R2", n, f"{n}", (mil(r["len"]) if r else "not joined") + f", {len(vias[n])} vias")


def eth():
    R = {n: route(n, pad_of("U7", n), pad_of("P1", n)) for p in ETH for n in p}
    table([(n, f"{pad_of('U7', n)} to {pad_of('P1', n)}", R[n]) for p in ETH for n in p])
    for p in ETH:
        for n in p:
            if joined("C", n, "U7 to P1", R[n]):
                width_rule("E1", n, R[n], p[1] if n == p[0] else p[0], W100, GAP, FAB)
    for p in ETH:
        pair_skew("E2", p[0][:-2], R[p[0]], R[p[1]], None, PHY + " (no figure)")
    clamps = [r for r in ("D501", "D604", "D605") if b.FindFootprintByReference(r)]
    dev = [pos(n) for n in PAD if n.split(".")[0] in ["U7"] + clamps]
    for p in ETH:
        for n in p:
            far = [(x, y) for x, y, _ in vias[n] if min(dist((x, y), q) for q in dev) > 6.0]
            rule("PASS" if not far else "FAIL", "E3", n, f"{n} vias near {', '.join(['U7'] + clamps[:-1])} or {clamps[-1]}",
                 f"{len(far)} of {len(vias[n])} further" + (": " + " ".join(f"({x:.2f},{y:.2f})" for x, y in far) if far else ""),
                 "6.0 mm from a pad", PHY + ' "vias only close to the device", 6.0 mm ' + PRJ)
    first_clamp("E4", [n for p in ETH for n in p], ["D501", "D604", "D605"], True)


def supplies():
    val = lambda n: PAD[n].GetParentFootprint().GetValue()
    # V3: Espressif's guide p.11-12 asks for 1 uF "near" the LDO outputs and their loads, 10 uF at VDD_LDO and VDD_DCDCC
    for rid, what, caps in (("V1", "100 nF", [n for n in PAD if n.startswith("C") and val(n).startswith("100n")]),
                            ("V3", "1 uF or more", [n for n in PAD if n.startswith("C") and "uF" in val(n)])):
        for net in [n for n in SUPPLIES if pads.get(n)]:
            near = []
            for u in sorted((n for n in pads[net] if n.startswith("U1.")), key=lambda n: int(n[3:]) if n[3:].isdigit() else 0):
                c = [(dist(pos(u), pos(cp)), cp.split(".")[0]) for cp in caps if PAD[cp].GetNetname() == net]
                near.append(f"{u[3:]} {min(c)[0]:.2f} {min(c)[1]}" if c else f"{u[3:]} none")
            rule("INFO", rid, net, f"{net} pin: mm to nearest {what}", ", ".join(near) or "no U1 pin")
    for n in DCDC:
        rule("INFO", "V2", n, f"{n} track", f"{track_len(n):.2f} mm / {track_len(n) / MIL:.0f} mil, {len(vias[n])} vias")
    # V4: both converters' input loop (input capacitor -> VIN pin -> GND pin -> capacitor), the one with the fast edges;
    # the 3.3 V converter is U13 (TPS62130, PVIN 11 and 12, PGND 15 and 16)
    loops = {"TLV62569DBVR": (("4",), ("2",), "tlv62569 p.13 section 10.1: input and output capacitors and the inductor as "
                              "close as possible to the IC"),
             "TPS62130RGTR": (("11", "12"), ("15", "16"), "tps62130 p.28 section 11.1: input and output capacitance as close "
                              "as possible to the IC pins, loops of high di/dt as small as possible")}
    for ic, cin in (("U4", "C202"), ("U13", "C108")):
        f = b.FindFootprintByReference(ic)
        if f is None or f.GetValue() not in loops or not b.FindFootprintByReference(cin):
            rule("INFO", "V4", ic, f"{ic} input loop ({cin})", "part not on this board" if f is None else f"no pins known for {f.GetValue()}")
            continue
        vins, gnds, src = loops[f.GetValue()]
        c1, c2 = pos(f"{cin}.1"), pos(f"{cin}.2")
        vin = min((pos(f"{ic}.{k}") for k in vins), key=lambda q: dist(q, c1))
        gnd = min((pos(f"{ic}.{k}") for k in gnds), key=lambda q: dist(q, c2))
        loop = [c1, vin, gnd, c2]
        area = abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]))) / 2
        near = lambda q: sum(1 for x, y, _ in vias["GND"] if dist((x, y), q) <= 1.2)
        rule("INFO", "V4", ic, f"{ic} input loop ({cin})",
             f"{cin} pad 1 to VIN {dist(c1, vin):.2f} mm, GND pin to {cin} pad 2 {dist(gnd, c2):.2f} mm, area through the four pad "
             f"centres {area:.1f} mm2, GND vias within 1.2 mm: {cin} {near(c2)}, {ic} pin {'/'.join(gnds)} {near(gnd)}",
             source=src)


def flash_branches():
    """Check both paths independently. A good parallel trace can hide a broken one in DRC."""
    common = None
    valid = True
    for layer in ("B.Cu", "In2.Cu"):
        r = route("VDD_FLASH", "U1.71", "U1.30", layers={"F.Cu", layer})
        ok, note = False, "no continuous path"
        if r:
            pair = {p for u, v, _, _ in r["steps"] for p in (u, v) if p[0] == "V"}
            if common is None:
                common = pair
            runs = [(length, info[1]) for _, _, length, info in r["steps"] if info and info[0] == layer]
            span = sum(length for length, _ in runs)
            wide = sum(length for length, w in runs if w >= 1.10 - TOL)
            neck = min((w for _, w in runs), default=0)
            entry = min((i[1] for _, _, _, i in r["steps"] if i and i[0] == "F.Cu"), default=0)
            # Project regression limits. The previous absolute 9.8 mm of broad
            # copper exceeds the entire new via span. Bound the narrow length,
            # minimum widths and wide fraction separately on BOTH conductors.
            ok = (len(pair) == 2 and pair == common and r["len"] <= 11.32
                  and entry >= .19 - TOL and neck >= .38 - TOL and span > 0
                  and wide >= .90 * span and span - wide <= .91)
            note = (f'{r["len"]:.3f} mm centre to centre, {len(pair)} vias, same pair {pair == common}, '
                    f'F.Cu min {entry:.3f} mm, branch min {neck:.3f} mm, '
                    f'{wide:.3f} of {span:.3f} mm at least 1.10 mm wide')
        rule("PASS" if ok else "FAIL", "V8a", layer, f"VDD_FLASH {layer}", note,
             "both branches <=11.32 mm, same 2 vias, entries >=0.19 mm, branch >=0.38 mm, "
             ">=90% at 1.10 mm or more, <=0.91 mm narrower", PRJ + " Rev D layout regression")
        valid &= ok
    return valid


def decoupling():
    """V5 to V8: the P4's supply pins against their own capacitors, the ADC capacitors, the LDO links."""
    # the assignment of tools/pcb.py decoupling(): the p4-core sheet's rows read "... pad N: ...", nearest first
    sheet, mine, pad = sch.Sheet("p4-core"), collections.defaultdict(list), None
    importlib.import_module("sheets.p4_core").build(sheet)
    for kind, item in sheet.items:
        if kind == "group":
            pad = None
        elif kind == "part" and item["ref"].startswith("C"):
            m = re.search(r"pad (\d+)", item["src"])
            pad = m.group(1) if m else None if item["src"] else pad
            if pad:
                mine[pad].append(item["ref"])
    order, skipped = [], []
    for pin in sorted(mine, key=int):
        u = f"U1.{pin}"
        net, lims = PAD[u].GetNetname(), DECAP.get(pin, ())
        parts, bad, ds = [], False, []
        for k, c in enumerate(mine[pin]):
            lim, via_ok = lims[k] if k < len(lims) else (None, 1)
            limit = f" [<= {lim} mm{'' if via_ok else ', no via'}]" if lim else " [no limit]"
            f, cp = b.FindFootprintByReference(c), pad_of(c, net)
            if f is None or cp is None:
                parts.append(f"{c} " + ("part not on this board" if f is None else f"{f.GetValue()} not on {net}") + limit)
                bad, ds = True, None
                continue
            straight, r = dist(pos(u), pos(cp)), route(net, u, cp)
            d, nv, how = ((between_pads(r, u, cp), via_count(r), f" between the pads ({r['len']:.2f} mm pad centre to pad centre)") if r
                          else (plane_path(net, u, cp), 2, " through the plane"))
            if d is None:
                parts.append(f"{c} {f.GetValue()} {straight:.2f} mm straight, not joined by copper{limit}")
                bad = True
                if ds is not None:
                    ds.append((c, straight, False))
                continue
            if (lim is not None and d > lim + TOL) or (nv > 0 and not via_ok):
                bad = True
            parts.append(f"{c} {f.GetValue()} {straight:.2f} mm straight, {d:.2f} mm of copper{how}, {nv} via" + "s" * (nv != 1) + limit)
            if ds is not None:
                ds.append((c, d, True))
        rule("FAIL" if bad else "PASS", "V5", u, f"{u} ({net})", "; ".join(parts), "per capacitor in [ ]",
             PRJ + " decoupling targets, sheet p4-core")
        if ds is None:
            skipped.append(pin)
        elif len(ds) > 1:
            if not all(x[2] for x in ds):          # not every one joined: straight distances
                ds = [(c, dist(pos(u), pos(pad_of(c, net))), False) for c, _, _ in ds]
            if any(x[1] > y[1] + TOL for x, y in zip(ds, ds[1:])):
                order.append(f"{pin}: " + ", ".join(f"{c} {d:.2f}" + ("" if j else " straight") for c, d, j in ds))
    rule("FAIL" if order else "PASS", "V6", "*", "capacitors of a pin not in the sheet's order (mm of copper)",
         ("; ".join(order) or "none") + (f"; not judged (a part not on this board): pins {', '.join(skipped)}" if skipped else ""),
         "nearest first, as the sheet lists them", PRJ + ": sheet p4-core")

    for pin in ADC_PINS:          # V7: HDG p.19 "place a 0.1 uF capacitor to ground near the pin" (no distance given)
        u = f"U1.{pin}"
        net = PAD[u].GetNetname()
        caps = [f.GetReference() for f in b.GetFootprints() if f.GetReference().startswith("C") and len(f.Pads()) == 2
                and {q.GetNetname() for q in f.Pads()} == {net, "GND"}]
        if not caps:
            rule("FAIL", "V7", net, f"{u} ({net}) ADC capacitor", "no capacitor to GND on the net", f"{ADC_MAX} mm (judged)", ESP + " HDG p.19")
            continue
        c = min(caps, key=lambda c: dist(pos(u), pos(pad_of(c, net))))
        cp = pad_of(c, net)
        r = route(net, u, cp)
        d = between_pads(r, u, cp) if r else None
        rule("PASS" if r and d <= ADC_MAX + TOL else "FAIL", "V7", net, f"{u} ({net}) ADC capacitor",
             f"{c} {dist(pos(u), pos(cp)):.2f} mm straight, " + (f"{d:.2f} mm of copper between the pads ({r['len']:.2f} mm pad centre to pad "
                                                                 f"centre), {via_count(r)} vias" if r else "not joined by tracks"),
             f"{ADC_MAX} mm of copper between the pads (judged)", ESP + ' HDG p.19 "near the pin" (no figure)')

    for net, a, z in LDO_LINKS:   # V8: the LDO outputs to the pins they feed
        r = route(net, f"U1.{a}", f"U1.{z}")
        what = f"{net} link pin {a} to pin {z}"
        src = PRJ + " LDO routing goal. HDG p.24 gives no width for these rails"
        if r is None:
            rule("FAIL", "V8", f"{a}-{z}", what, "not joined by tracks", f"{LINK_MAX} mm, {LINK_VIAS} vias", src)
            continue
        nv = via_count(r)
        ws = list(samples(r))
        narrow = min((w for _, _, w, _ in ws), default=min(r["widths"], default=0.0))
        wide = sum(dl for _, _, w, dl in ws if w >= 1.0 - TOL)
        lays = " ".join(f"{l.split('.')[0]} {v:.1f}" for l, v in sorted(r["layers"].items()))
        reviewed = (net == "VDD_FLASH" and flash_branches()
                    and dist(pos("U1.71"), pos("U1.30")) > LINK_MAX and nv == LINK_VIAS)
        rule("PASS" if r["len"] <= LINK_MAX + TOL and nv <= LINK_VIAS else "FAIL", "V8", f"{a}-{z}", what,          # exceptions by link
             f"{r['len']:.2f} mm, {nv} via" + "s" * (nv != 1) + f", layers (mm) {lays}; narrowest {narrow:.2f} mm beyond the pad "
             f"entries, {wide:.1f} mm of it 1 mm wide or more", f"{LINK_MAX} mm, {LINK_VIAS} vias; width INFO", src, reviewed=reviewed)


SDIO_ON = [("U1", n) for n in SDIO] + [("U2", C5[n]) for n in SDIO]
BLOCKS = [  # name, title, what it needs, measure
    ("general", "General", lambda: [], lambda: general(FAST_SEL)),
    ("dsi", "DSI, U1 to J2", lambda: missing(["U1", "J2"], on=[(r, n) for r in ("U1", "J2") for n in FAST_OF["dsi"]]),
     lambda: mipi(DSI, "J2", False)),
    ("usb", "USB", lambda: missing(["U1", "J1", "P1"], ["J1.A6", "J1.A7"],
                                   [("U14", n) for n in USB[1] + USB[2]] + [("U1", n) for n in ("/USBC_DP", "/USBC_DN", "/ACC_USB_DP", "/ACC_USB_DN")]
                                   + [("P1", "/ACC_USB_DP"), ("P1", "/ACC_USB_DN")],
                                   [("/USBC_DP", "/misc/USB_LINK_DP"), ("/USBC_DN", "/misc/USB_LINK_DN")]), usb),
    ("sdio", "SDIO, U1 to series part to U2", lambda: missing(["U1", "U2"], on=SDIO_ON, parts=[(n, C5[n]) for n in SDIO]), sdio),
    ("crystal", "40 MHz crystal", lambda: missing(["U1", "Y1"], ["U1.99", "U1.100"],
                                                  [("U1", "/p4-core/XTAL_P"), ("U1", "/p4-core/XTAL_N"),
                                                   ("Y1", "/p4-core/XTAL_P_X"), ("Y1", "/p4-core/XTAL_N_X")],
                                                  [("/p4-core/XTAL_P", "/p4-core/XTAL_P_X"), ("/p4-core/XTAL_N", "/p4-core/XTAL_N_X")]),
     crystal),
    ("rmii", "RMII", lambda: missing(["U1", "U7"], ["U1.93", "U7.10"],
                                     parts=[("/ethernet/PHY_CLKO", "/RMII_REF_CLK")]), rmii),
    ("eth", "Ethernet pairs, U7 to P1", lambda: missing(["U7", "P1", "D501"], on=[(r, n) for r in ("U7", "P1") for n in FAST_OF["eth"]]),
     eth),
    ("supplies", "P4 supplies and core DCDC (INFO)", lambda: missing(["U1"]), supplies),
    ("decoupling", "P4 supply pins against their own capacitors, ADC capacitors, LDO links", lambda: missing(["U1"]), decoupling),
]
only = args.only.split(",") if args.only else [name for name, *_ in BLOCKS]
if set(only) - {name for name, *_ in BLOCKS}:
    ap.error(f"--only: unknown group {', '.join(sorted(set(only) - {name for name, *_ in BLOCKS}))}")
# G3, G4, G5 judge the fast nets of the named groups; with none of them named, all fast nets
sel = [g for g in FAST_OF if g in only]
FAST_SEL = [n for n in FAST if any(n in FAST_OF[g] for g in sel)] if sel else FAST

say(f"Layout check of {board.relative_to(sch.ROOT) if board.is_relative_to(sch.ROOT) else board.name}")
say(f"File date {time.strftime('%Y-%m-%d %H:%M', time.localtime(board.stat().st_mtime))}; "
    f"run {time.strftime('%Y-%m-%d %H:%M')}; zone fills as saved in the file")
say(f"Stack-up: {STACKUP}")
for name, title, needs, measure in BLOCKS:
    if name not in only:
        continue
    say(f"\n== {title}")
    gone = needs()
    if gone:
        rule("FAIL", name, "*", "cannot be measured", ", ".join(gone))
    else:
        measure()

say("\n" + "Summary: " + ", ".join(f"{counts[k]} {k}" for k in ("PASS", "FAIL", "EXCEPTION", "WARN", "INFO")))
text = "\n".join(out) + "\n"
sys.stdout.write(text)
if args.report:
    pathlib.Path(args.report).write_text(text)
sys.exit(1 if counts["FAIL"] else 0)
