"""Group south (usb): both USB pairs of the P4, the connector field J1 / P1 as far as it interlocks with them.

Floorplan: docs/research/plan.md, contracts U1, U2. Both pairs on F.Cu all the way, 90 ohm (W90,
GAP), no via, over the unbroken ground plane In1.

Accessory pair (P4 pins 49/50, high speed): ring exits (45.825 / 46.175, 31.1) -> east along y 31.8 inside U1's top
box -> south in the channel at x 48.6 (west pair) -> right turn at J2's south-east corner -> west along y 52.5 (north
lane) -> south at x 28.0 -> D603 flow-through (DN pads 10 -> 1 at x 27.75, DP 9 -> 2 at x 28.25, under the body) ->
P1 a9 / a8. Two pairs of opposite corners: no P/N flip, the skew of the corners cancels.
USB-C pair (pins 52/53 behind R702 / R701, full speed): R702.1 / R701.1 -> east along y 29.44 -> south in the channel
at x 49.85 (east pair) -> west along y 53.5 (south lane) -> D701 flow-through (DN 3 -> 4, DP 1 -> 6) -> column x 40.0
between a5 / a4 -> inter-row y 61.5 west -> column x 37.0 between b6 / b5 -> J1 B7 (DN) / B6 (DP). J1's joins B7-A7
(north of the row) and B6-A6 (south) as tools/pcb.py bridge_usb() draws them; check_layout ends the paths at A7 / A6.
Clamps: TI tpd4e05u06.pdf p.16 (7.4.1: as close to the connector as possible, protected traces straight, no other
traces beside them); ST usblc6-2.pdf p.5 (2.3: data, VBUS and GND tracks to the pins as short as possible; Figure 6
"optimized layout": the lines run straight through pins 1-6 and 3-4).
"""
import math
import sys

import route
from critical import GAP, GVIA, VIA, W90
from route import bump, length, offset

H = (W90 + GAP) / 2          # half pitch of the 90 ohm pair, 0.14285 mm
PWR = 0.2                    # thin supply link (power class minimum)
SIG = 0.1                    # slow signal

XA, XU = 48.6, 49.85         # channel: accessory pair centre, USB-C pair centre (U1: x 48.15..50.45)
YA, YU = 52.5, 53.5          # lanes west (U2: y 52.2..54.0); ACC DN edge at the corner stays south of y 52.10
YE = 29.443                  # USB-C pair's run east from R701 / R702 (DP 29.3, DN 29.586)
YR = 31.8                    # accessory pair's run east from the exits (inside U1's top box, y <= 33.0)
X40, X37, YIR = 40.0, 37.0, 61.5    # USB-C pair in P1's field: column a5/a4, column b6/b5, between the rows

PLACE = {
    # this group's own clamps
    "D603": (28.75, 57.29, 90),
    "D701": (41.15, 56.1, 270),       # courtyard 0.10 mm from D605's
    # tools/crit/long.py: the accessory lines' clamp and series resistors
    "D602": (33.05, 58.15, 270),      # room for vias north of its line pads below the P2 band
    "R601": (30.53, 54.6, 270), "R602": (31.66, 54.6, 90), "R607": (32.79, 54.6, 270),
    "R605": (33.92, 54.6, 270), "R603": (35.05, 54.6, 270),      # row north of the band, PAD side south
    # tools/crit/power.py: CC resistors, west of J1 (CC2 cannot reach x 44 past the USB-C pair and VBUS)
    "R101": (31.0, 65.7, 270), "R103": (29.85, 65.7, 270),
    "R102": (31.0, 67.9, 270), "R105": (29.85, 67.9, 270),
}
ZONES = []
# pads that hold a via of their own (tools/critical.py collects VIA_IN_PAD and NO_VIA when it is imported, so both are
# fixed here and not filled in build())
VIA_IN_PAD = [("D603", "3"), ("D701", "2"), ("D701", "5"), ("D602", "8"), ("R101", "2"), ("R102", "2"),
              ("J1", "A4"), ("J1", "B9"), ("J1", "A9"), ("J1", "B4"), ("D101", "1"),
              ("J1", "A1"), ("J1", "B12"), ("J1", "B1"), ("J1", "A12")]
# no via of the autorouter's beside the pairs: its antipad in In1 would cut the reference under them (pair edge + 0.3)
E = H + W90 / 2 + 0.3
NO_VIA = [
    (45.45, 31.3, XA + E, YR + E),                  # accessory pair, run east from the exits
    (46.3, YE - E, 50.66, YE + E),                  # USB-C pair, run east from R702 / R701
    (XA - E, YE - E, 50.66, YU + E),                # the channel (DP's bumps reach x 50.36)
    (28.0 - E, 52.10, XA - E, YA + E),              # accessory lane west (north edge on D2/D3's line)
    (41.6, YU - E, XA - E, YU + E),                 # USB-C lane west to D701
    (28.0 - E, 52.10, 28.0 + E, 56.05),             # accessory pair south to D603
    (26.2, 58.0, 29.8, 59.1),                       # D603 to a9 / a8
    (X40 - E, 57.0, 42.4, 58.6),                    # D701 to column x 40
    (X40 - E, 57.0, X40 + E, YIR + E),              # column x 40 between a5 / a4
    (X37 - E, YIR - E, X40 + E, YIR + E),           # between the rows
    (X37 - E, YIR - E, X37 + E, 63.8),              # column x 37 between b6 / b5
    (35.95, 63.5, 38.05, 65.3),                     # split to J1 B7 / B6
]
LENS = {}


def bumps(pts, a, b, extra, side, hmax=0.3):
    """pts with its straight piece a-b replaced by n small bumps to `side` that add `extra` in all."""
    i = next(k for k in range(len(pts) - 1) if math.dist(pts[k], a) < 1e-6 and math.dist(pts[k + 1], b) < 1e-6)
    n = max(1, math.ceil(extra / (2 * (math.sqrt(2) - 1) * hmax)))
    cuts = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
    mid = [q for u, v in zip(cuts, cuts[1:]) for q in bump(u, v, extra / n, side, 0.25)]
    return route.clean(pts[:i] + mid + pts[i + 2:])


def split(pts, a, b):
    """Inserts the points a, b (in travel order) into the straight segment of pts that holds both."""
    for k in range(len(pts) - 1):
        p, q = pts[k], pts[k + 1]
        if route.seg_dist(a, p, q) < 1e-6 and route.seg_dist(b, p, q) < 1e-6 and math.dist(p, a) < math.dist(p, b):
            return pts[:k + 1] + [a, b] + pts[k + 1:]
    raise ValueError(f"no segment holds {a} and {b}")


def acc(pad, plan):
    """Accessory pair: exits to P1 a9 (DN) / a8 (DP). Returns the tracks' lengths from the exits to the pads' centres."""
    en, ep = (45.825, 31.1), (46.175, 31.1)
    c = [(46.0, 31.132), (46.0, YR - 0.5), (46.5, YR), (XA - 0.5, YR), (XA, YR + 0.5),
         (XA, YA - 0.5), (XA - 0.5, YA), (28.5, YA), (28.0, YA + 0.5), (28.0, 56.2)]
    dn = [en] + offset(c, -H)          # heading south DN is west (right of travel)
    dp = [ep] + offset(c, H)
    p10, p1, p9, p2 = (pad("D603", n) for n in (10, 1, 9, 2))
    a9, a8 = pad("P1", "a9"), pad("P1", "a8")
    # into D603's north row (pitch 0.5), straight under the body to the south row, then out to the contacts
    dn += [(p10[0], 56.2 + (dn[-1][0] - p10[0])), p10, p1, (p1[0], 58.3), (26.8, 58.3 + p1[0] - 26.8)]
    dp += [(p9[0], 56.2 + (p9[0] - dp[-1][0])), p9, p2, (p2[0], 58.3), (29.2, 58.3 + 29.2 - p2[0])]
    dn, dp = route.clean(dn), route.clean(dp)
    ln = length(dn) + math.dist(dn[-1], a9)
    lp = length(dp) + math.dist(dp[-1], a8)
    print(f"  ACC skew before the bumps (DP - DN) {lp - ln:+.4f} mm", file=sys.stderr)
    if abs(lp - ln) > 0.01:
        # bumps in the channel: on DP to the east (towards the USB-C pair) or on DN to the west (0.24 mm to x 48.15)
        if lp < ln:
            pa, pb = (XA + H, 36.0), (XA + H, 44.0)
            dp = bumps(split(dp, pa, pb), pa, pb, ln - lp, 1, 0.3)
        else:
            pa, pb = (XA - H, 36.0), (XA - H, 44.0)
            dn = bumps(split(dn, pa, pb), pa, pb, lp - ln, -1, 0.2)
    plan.track("/ACC_USB_DN", "F.Cu", W90, dn)
    plan.track("/ACC_USB_DP", "F.Cu", W90, dp)
    # D603 GND: pad 8 joined to pad 3 under the body, via in pad 3 (south row, outside the P2 band)
    g8, g3 = pad("D603", 8), pad("D603", 3)
    plan.track("GND", "F.Cu", PWR, [g8, g3])
    plan.via("GND", *g3, *GVIA)
    return {"/ACC_USB_DN": length(dn) + math.dist(dn[-1], a9), "/ACC_USB_DP": length(dp) + math.dist(dp[-1], a8)}


def usbc(pad, plan):
    """USB-C pair: R702.1 (DN) / R701.1 (DP) to J1 B7 / B6, J1's joins, D701's GND and VBUS vias."""
    r2, r1 = pad("R702", 1), pad("R701", 1)
    p3, p4, p1, p6 = (pad("D701", n) for n in (3, 4, 1, 6))
    b7, b6, a7, a6 = (pad("J1", n) for n in ("B7", "B6", "A7", "A6"))
    # north part: east run (DP north), channel, lane west (DN north), turn south into D701 (DP inner)
    c1 = [(48.0, YE), (XU - 0.5, YE), (XU, YE + 0.5), (XU, YU - 0.5), (XU - 0.5, YU), (43.0, YU)]
    dn = [r2, (r2[0], YE + H - 0.2), (r2[0] + 0.2, YE + H)] + offset(c1, -H)
    dp = [r1, (r1[0], YE - H - 0.2), (r1[0] + 0.2, YE - H)] + offset(c1, H)
    dp += [(p1[0] + 0.3, YU + H), (p1[0], YU + H + 0.3), p1, p6, (p6[0], 57.6)]
    dn += [(p3[0] + 0.3, YU - H), (p3[0], YU - H + 0.3), p3, p4, (p4[0], 57.6)]
    # south part: column 40, inter-row west, column 37, split to B7 / B6
    yc = 57.6 + (p6[0] - (X40 + H))                    # DP's diagonal from pad 6 reaches its lane here
    c2 = [(X40, yc), (X40, YIR - 0.5), (X40 - 0.5, YIR), (X37 + 0.5, YIR), (X37, YIR + 0.5), (X37, 63.6)]
    dn += [(X40 - H, 57.6 + (p4[0] - (X40 - H)))] + offset(c2, -H)[1:]
    dp += offset(c2, H)
    ys = 63.6 + (X37 - H - b7[0])                       # the split reaches the pads' columns
    dn += [(b7[0], ys), (b7[0], b7[1] - 0.655)]          # ends on the start of the B7-A7 join
    dp += [(b6[0], ys), b6]
    dn, dp = route.clean(dn), route.clean(dp)
    # J1's joins, as tools/pcb.py bridge_usb(): DP B6-A6 below the row, DN B7-A7 above it, 0.1 mm
    y = b6[1]
    br_p = [a6, (a6[0], y + 0.655), (a6[0] + 0.18, y + 0.835), (b6[0] - 0.18, y + 0.835), (b6[0], y + 0.655), b6]
    br_n = [b7, (b7[0], y - 0.655), (b7[0] + 0.18, y - 0.835), (a7[0] - 0.18, y - 0.835), (a7[0], y - 0.655), a7]
    lp = length(dp) + length(br_p)
    ln = length(dn) + length(br_n[1:])
    print(f"  USB-C skew before the bumps (DP - DN) {lp - ln:+.4f} mm", file=sys.stderr)
    # bumps in the channel, 36.0..50.0: DN to the west (0.83 mm to the accessory pair), DP to the east (to x 50.36)
    ya, yb = 36.0, 50.0
    if lp > ln:
        pa, pb = (XU - H, ya), (XU - H, yb)
        dn = bumps(split(dn, pa, pb), pa, pb, lp - ln, -1, 0.3)
    else:
        pa, pb = (XU + H, ya), (XU + H, yb)
        dp = bumps(split(dp, pa, pb), pa, pb, ln - lp, 1, 0.3)
    plan.track("/USBC_CONN_DN", "F.Cu", W90, dn)
    plan.track("/USBC_CONN_DP", "F.Cu", W90, dp)
    plan.track("/USBC_CONN_DP", "F.Cu", 0.1, br_p)
    plan.track("/USBC_CONN_DN", "F.Cu", 0.1, br_n)
    # D701: GND pad 2 straight to the plane through a via in the pad (north of it lies eth's In2 strip E1)
    g2 = pad("D701", 2)
    plan.via("GND", g2[0], 55.0, *GVIA)
    return {"/USBC_CONN_DN": length(dn) + length(br_n[1:]), "/USBC_CONN_DP": length(dp) + length(br_p)}


def field(pad, plan):
    """The accessory lines between R601..R607, D602 and P1's row b; CC1 and CC2; VBUS; J1's ground."""
    P = lambda n: pad("P1", n)
    # ---- accessory lines. D602's line pads (north row) are dead ends: INT_N and IO2 change to B.Cu through a via
    # right above their pad, IO1 through a via east of pad 1; ID stays on F.Cu (west of the others at the clamp, east
    # of them at the contacts) and goes down to B.Cu in the inter-row channel west of the USB-C pair.
    d = {n: pad("D602", n) for n in (1, 2, 3, 4, 5, 8)}
    yv = 57.2                                                    # via row: edge 57.0, south of the P2 band
    # ID: R601.2 - R602.1 - T above pad 5 - column x 31 - inter-row - via - B.Cu column 37 - under row b - b4
    r601, r602 = pad("R601", 2), pad("R602", 1)
    plan.track("/expansion/ACC_ID", "F.Cu", SIG, [r601, r602])
    xt, yt = r602[0], d[5][1] - 0.33
    plan.track("/expansion/ACC_ID", "F.Cu", SIG, [(xt, yt), (d[5][0] - 0.06, yt + d[5][0] - 0.06 - xt)])
    vid = (36.0, 61.75)
    plan.track("/expansion/ACC_ID", "F.Cu", SIG, [r602, (xt, yt), (xt, 58.34), (31.0, 58.34 + xt - 31.0),
                                                  (31.0, 61.25), (31.35, 61.6), (vid[0] - 0.15, 61.6), vid])
    plan.via("/expansion/ACC_ID", *vid, *GVIA)
    b4 = P("b4")
    plan.track("/expansion/ACC_ID", "B.Cu", SIG, [vid, (36.7, vid[1]), (X37, vid[1] + 0.3), (X37, 63.85), (X37 + 0.3, 64.15),
                                                  (40.25, 64.15), (40.85, 63.55)])
    # INT_N: R607.2 - via above pad 4 - B.Cu column x 31 - inter-row - b7
    r = pad("R607", 2)
    v = (d[4][0], yv)
    plan.track("/expansion/ACC_INT_N_PAD", "F.Cu", SIG, [r, (r[0], yv - (r[0] - v[0])), v, (v[0], d[4][1] - 0.18)])
    plan.via("/expansion/ACC_INT_N_PAD", *v, *GVIA)
    b7 = P("b7")
    plan.track("/expansion/ACC_INT_N_PAD", "B.Cu", SIG, [v, (v[0], 57.5), (31.0, 57.5 + v[0] - 31.0), (31.0, 61.15), (31.35, 61.5),
                                                         (b7[0] - 0.3, 61.5), (b7[0], 61.8), (b7[0], 62.3)])
    # IO2: R605.2 - via above pad 2 - B.Cu column x 34 (west lane) - inter-row (south lane) - b6
    r = pad("R605", 2)
    v = (d[2][0], yv)
    plan.track("/expansion/ACC_IO2_PAD", "F.Cu", SIG, [r, (r[0], yv - (r[0] - v[0])), v, (v[0], d[2][1] - 0.18)])
    plan.via("/expansion/ACC_IO2_PAD", *v, *GVIA)
    b6 = P("b6")
    plan.track("/expansion/ACC_IO2_PAD", "B.Cu", SIG, [v, (v[0], 57.5), (33.85, 57.8), (33.85, 61.35), (34.15, 61.65),
                                                       (b6[0] - 0.3, 61.65), (b6[0], 61.95), (b6[0], 62.3)])
    # IO1: R603.2 - via east of pad 1 - pad 1; B.Cu column x 34 (east lane) - inter-row (north lane) - b5
    r = pad("R603", 2)
    v = (d[1][0] + 0.65, d[1][1])
    plan.track("/expansion/ACC_IO1_PAD", "F.Cu", SIG, [r, (r[0], v[1] - (r[0] - v[0])), v, (d[1][0] + 0.05, d[1][1])])
    plan.via("/expansion/ACC_IO1_PAD", *v, *GVIA)
    b5 = P("b5")
    plan.track("/expansion/ACC_IO1_PAD", "B.Cu", SIG, [v, (34.15, v[1] + v[0] - 34.15), (34.15, 61.05), (34.45, 61.35),
                                                       (b5[0] - 0.3, 61.35), (b5[0], 61.65), (b5[0], 62.3)])
    # D602 GND: pad 3 joined to pad 8 under the body, via in pad 8
    plan.track("GND", "F.Cu", PWR, [d[3], d[8]])
    plan.via("GND", *d[8], *GVIA)

    # ---- CC: CC1 on F.Cu under row b to R101 / R103; CC2 through a via north of B5, B.Cu under row b, a via west of
    # J1, F.Cu between the two resistor rows to R102 / R105
    c1, c2 = pad("J1", "A5"), pad("J1", "B5")
    q101, q103, q102, q105 = pad("R101", 1), pad("R103", 1), pad("R102", 1), pad("R105", 1)
    ycc1 = 64.45
    plan.track("/power/USBC_CC1", "F.Cu", SIG, [c1, (c1[0], ycc1), (q103[0], ycc1), q103])
    plan.track("/power/USBC_CC1", "F.Cu", SIG, [(q101[0], ycc1), q101])
    vc2a, vc2b = (c2[0], 64.6), (31.85, 66.8)
    plan.track("/power/USBC_CC2", "F.Cu", SIG, [c2, vc2a])
    plan.via("/power/USBC_CC2", *vc2a, *GVIA)
    plan.track("/power/USBC_CC2", "B.Cu", SIG, [vc2a, (32.15, vc2a[1]), (vc2b[0], vc2a[1] + 0.3), vc2b])
    plan.via("/power/USBC_CC2", *vc2b, *GVIA)
    plan.track("/power/USBC_CC2", "F.Cu", SIG, [vc2b, (q105[0], vc2b[1]), q105])
    plan.track("/power/USBC_CC2", "F.Cu", SIG, [(q102[0], vc2b[1]), q102])
    for ref in ("R101", "R102"):                      # 5.1k Rd to ground: via in the pad
        g = pad(ref, 2)
        plan.via("GND", *g, *GVIA)

    # ---- VBUS: two vias in each of J1's VBUS pads, B.Cu 1.0 mm under the receptacle to four vias in D101 pad 1
    vw, ve, dd = pad("J1", "A4"), pad("J1", "A9"), pad("D101", 1)
    for x in (vw[0], ve[0]):
        for y in (65.55, 66.15):
            plan.via("VBUS", x, y, *VIA)
    yrun = 68.3
    plan.track("VBUS", "B.Cu", 1.0, [(vw[0], 65.55), (vw[0], 65.85), (vw[0] + 0.5, 66.35), (vw[0] + 0.5, yrun),
                                     (dd[0], yrun), (dd[0], dd[1] + 0.3)])
    plan.track("VBUS", "B.Cu", 1.0, [(ve[0], 65.55), (ve[0], 65.85), (ve[0] - 0.5, 66.35), (ve[0] - 0.5, yrun)])
    for dx in (-0.4, 0.4):
        for dy in (-0.3, 0.3):
            plan.via("VBUS", dd[0] + dx, dd[1] + dy, *VIA)
    # D701 pad 5: via in the pad, B.Cu down column x 40, a via below the inter-row run, F.Cu into J1's A9/B4 pad
    p5 = pad("D701", 5)
    v5, v6 = (p5[0], 57.25), (X40, 62.6)
    plan.via("VBUS", *v5, *VIA)
    plan.track("VBUS", "B.Cu", PWR, [v5, (X40, v5[1] + v5[0] - X40), v6])
    plan.via("VBUS", *v6, *VIA)
    plan.track("VBUS", "F.Cu", PWR, [v6, (X40, 64.2), (ve[0], 64.2 + X40 - ve[0]), (ve[0], ve[1] - 0.4)])

    # ---- J1's ground pads: to the front shell tabs (plated slots, on every plane) and a via in each
    for gp, sh in (("A1", 32.68), ("B1", 41.32)):
        g = pad("J1", gp)
        plan.track("GND", "F.Cu", 0.3, [g, (sh, g[1])])
        plan.via("GND", g[0], 65.6, *GVIA)


def build(pad):
    plan = route.Plan()
    LENS.clear()
    LENS.update(acc(pad, plan))
    LENS.update(usbc(pad, plan))
    field(pad, plan)
    for n, v in sorted(LENS.items()):
        print(f"  my part {n:22s} {v:8.3f} mm {v / 0.0254:7.1f} mil", file=sys.stderr)
    return plan
