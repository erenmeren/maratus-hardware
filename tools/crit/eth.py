"""Group eth: RMII P4 (U1) <-> PHY (U7) with the 50 MHz clock, MDC/MDIO/RESET, and the two 100 ohm pairs
from the PHY through the ESD array D501 to the rear contacts P1.

U7 is turned by -90 degrees and moved to (61.5, 22.0): its west face then carries TXD0 and the clock and strap
pins, TXD1 sits at the north-west corner and TX_EN on the north face, RXD1/RXD0/CRS_DV at the south-west corner,
the pairs leave the east face in the order that the ESD array and the way south need (no crossing).

Since 2026-12-13 (six layers) the pairs' long runs, both branches of the 50 MHz clock and TX_EN's way under the
P4's north side lie on the inner signal layer, between two ground planes; they ran on B.Cu over the 3V3 plane.
The slow lines of the band (reset, MDIO, MDC) stay on B.Cu.
"""
import math

import critical
import route
from critical import GAP, GAP_IN, GVIA, INNER, VIA, W100, W100_IN, W50, W50_IN
from route import bump, length, offset, walk

PLACE = {
    "U7": (61.5, 22.0, -90),
    "R506": (57.78, 22.6, 180),     # PHY_CLKO (east pad) -> RMII_REF_CLK, at the source pin 14
    "R507": (57.78, 21.0, 0),       # RMII_REF_CLK (west pad) -> PHY_CLKI, at pin 10
    "R508": (55.43, 22.6, 0),       # DNP: ETH_REFCLK_ALT (west) -> RMII_REF_CLK (east), stub to the clock node
    "R510": (55.2, 24.0, 180),      # PHY_RXD1 (east) -> RMII_RXD1 (west)
    "R509": (55.2, 25.13, 180),     # PHY_RXD0 -> RMII_RXD0
    "R511": (55.2, 26.26, 180),     # PHY_CRS_DV -> RMII_CRS_DV
    "R512": (63.55, 26.0, 90),      # MDIO pull-up: MDIO (north pad) to PHY_3V3
    "R513": (65.0, 19.2, -90),      # RESET_N pull-down: RST (north pad) to GND
    "R502": (64.8, 25.4, -90),      # ISET (north pad) to GND
    "D501": (67.0, 25.6, -90),      # ESD array: I/O row north, west to east RX_N RX_P GND TX_N TX_P
}
ZONES = []
# Strips on the inner signal layer beside the pair runs, 0.25..0.40 mm from the line edges (E: centre to edge): the
# autorouter puts no track and no via there. Bumps of the skew fix reach 0.13 mm beyond a line edge.
# The pairs' runs west to P1 lie 2.9 mm higher since 2026-12-13 (P1 4.5 mm higher; the descents into row a shorter).
DY = -2.9
E = GAP_IN / 2 + W100_IN
X_RX, X_TX, Y_RX, Y_TX = 66.25, 67.75, 60.3 + DY, 61.2 + DY      # centre lines: the runs south, the runs west
NO_IN = [(X_RX - E - 0.40, 25.5, X_RX - E - 0.25, 54.0), (X_RX + E + 0.25, 25.5, X_TX - E - 0.25, 54.0),
         (X_TX + E + 0.25, 25.5, X_TX + E + 0.40, 54.0),
         (38.0, Y_RX - E - 0.40, 62.5, Y_RX - E - 0.25), (47.0, Y_RX + E + 0.1, 62.8, Y_TX - E - 0.1),
         (38.0, Y_RX + E + 0.25, 45.5, Y_RX + E + 0.40), (47.0, Y_TX + E + 0.25, 62.8, Y_TX + E + 0.40),
         # beside the 50 MHz clock's run east of the band's vias: no foreign via may open the planes round it
         (56.0, 14.55, 59.85, 14.98), (56.0, 15.32, 59.75, 15.75)]

RX, TX = ("/ETH_RX_P", "/ETH_RX_N"), ("/ETH_TX_P", "/ETH_TX_N")
CLK = "/RMII_REF_CLK"
JOG = 0.13      # a data line steps this far aside where a capacitor of the p4 group stands on the neighbouring pin's line


def pin(pad, n):
    return pad("U7", n)


def pair_lines(centre, left, right, pitch, extra=None, seg=None, n=4):
    """Lines of a coupled pair round `centre` (left net on the left of travel). extra: mm added to the line
    `extra[0]` by n bumps on centre segment index `seg`, away from the other line."""
    lines = {left: offset(centre, pitch / 2), right: offset(centre, -pitch / 2)}
    if extra and extra[1] > 1e-4:
        net, amount = extra
        side = 1 if net == left else -1
        pts = lines[net]
        s, e = pts[seg], pts[seg + 1]
        cuts = [(s[0] + (e[0] - s[0]) * k / n, s[1] + (e[1] - s[1]) * k / n) for k in range(n + 1)]
        lines[net] = pts[:seg] + [q for u, v in zip(cuts, cuts[1:]) for q in bump(u, v, amount / n, side, 0.25)] + pts[seg + 2:]
    return lines


def draw_pairs(pad, plan, extra):
    """Both pairs. Returns {net: path length U7 pad -> P1 pad} (via stubs to D501 not counted)."""
    p, p_in = W100 + GAP, W100_IN + GAP_IN
    xd, yd = PLACE["D501"][0], PLACE["D501"][1]
    out = {}
    for (P, N), y0, xv, top in ((RX, 22.8, X_RX, Y_RX), (TX, 21.6, X_TX, Y_TX)):
        x_pad = {P: xv + 0.25, N: xv - 0.25}         # D501 pads: RX_P xd-0.5, RX_N xd-1; TX_P xd+1, TX_N xd+0.5
        y_via = {P: yd - 1.0 if P == TX[0] else yd - 1.5, N: yd - 1.5 if N == TX[1] else yd - 1.0}
        pdn = {P: pad("D501", {RX[0]: 4, RX[1]: 5, TX[0]: 1, TX[1]: 2}[P]),
               N: pad("D501", {RX[0]: 4, RX[1]: 5, TX[0]: 1, TX[1]: 2}[N])}
        a = (63.65, y0)
        f = walk([a, (xv - 0.4, y0), (xv, y0 + 0.4), (xv, 23.45)])
        fl = pair_lines(f, P, N, p)
        b0 = 25.0 + 0.123
        # inner layer: south, a 45-degree turn to the west in the corner the brief allows, west, south into the pads
        c2 = 121.75 if P == TX[0] else 120.55          # x + y of the diagonal (TX outer)
        x_turn = 46.0 if P == TX[0] else 37.0
        ends = {net: pad("P1", {RX[0]: "a5", RX[1]: "a6", TX[0]: "a2", TX[1]: "a3"}[net]) for net in (P, N)}
        b = walk([(xv, b0), (xv, c2 - xv), (c2 - top, top), (x_turn + 0.5, top), (x_turn, top + 0.5)])
        bl = pair_lines(b, P, N, p_in, extra.get(P) or extra.get(N), seg=0)
        for net in (P, N):
            fp, bp = fl[net], bl[net]
            xq = x_pad[net]
            ftrack = fp + [(xq, fp[-1][1] + abs(xq - fp[-1][0])), (xq, y_via[net])]
            plan.track(net, "F.Cu", W100, ftrack)
            plan.track(net, "F.Cu", W100, [(xq, y_via[net]), (xq, pdn[net][1] - 0.1)])   # stub to the ESD pad
            plan.via(net, xq, y_via[net], *VIA)
            (end, end_y), last = ends[net], bp[-1]
            # 45 degrees from the pair's end into the pad; straight down to its centre if that is short of it (to the
            # centre since 2026-12-13: the autorouter added the last 0.2 mm itself, in the outer layers' width)
            down = [(end, last[1] + abs(end - last[0]))]
            if down[0][1] < end_y:
                down.append((end, end_y))
            btrack = [(xq, y_via[net]), (xq, bp[0][1] - abs(xq - bp[0][0]))] + bp + down
            plan.track(net, INNER, W100_IN, btrack)
            out[net] = length([pin(pad, {RX[0]: 27, RX[1]: 26, TX[0]: 30, TX[1]: 29}[net])] + ftrack) + length(btrack)
    for x, y in ((xd, yd - 1.25), (xd - 1.6, yd - 1.0), (xd + 1.6, yd - 1.0)):
        plan.via("GND", x, y, *GVIA)
    plan.track("GND", "F.Cu", 0.15, [pad("D501", 3), (xd, yd - 1.25)])
    return out


def pairs(pad, plan):
    trial = draw_pairs(pad, route.Plan(), {})
    extra = {}
    for P, N in (RX, TX):
        d = trial[P] - trial[N]
        extra[N if d > 0 else P] = (N if d > 0 else P, abs(d))
    got = draw_pairs(pad, plan, extra)
    return got


# ---- RMII data lines on F.Cu ------------------------------------------------------------------------------
def data(pad, plan):
    w = 0.1
    u = lambda n: pad("U1", n)
    # TXD1: P4 pin 66 -> north-west corner, into pin 8 from the north. Since 2026-12-14 it steps 0.13 mm south past
    # C223, the capacitor on pin 67's line (tools/crit/p4.py): 0.12 mm from its pad and from TXD0
    y = u(66)[1]
    plan.track("/RMII_TXD1", "F.Cu", w, [u(66), (50.42, y), (50.55, y + JOG), (52.72, y + JOG), (52.85, y)]
               + walk([(52.85, y), (53.5, y), (55.425, 19.4), (60.1, 19.4), (60.1, 19.8)], True)[1:])
    # TXD0: pin 65 -> pin 9 from the north-west
    plan.track("/RMII_TXD0", "F.Cu", w, walk([u(65), (53.9, u(65)[1]), (55.575, 20.0), (58.65, 20.0), (59.3, 20.65), (59.45, 20.65)][:4], True)
               + [(59.25, 20.6), (59.45, 20.6)])
    # RX lines through their series parts
    r = lambda ref, n: pad(ref, n)
    # RXD1 and RXD0 pass C218, the capacitor on pin 59's line between them, 0.13 mm further out each (0.12 mm from
    # its pads, from MDC and from CRS_DV); RXD1 comes down to its resistor's row east of the capacitor
    y = u(60)[1]
    plan.track("/RMII_RXD1", "F.Cu", w, [u(60), (50.42, y), (50.55, y - JOG), (52.7, y - JOG), (52.7 + 23.875 - y + JOG, 23.875),
                                         (r("R510", 2)[0], 23.875), r("R510", 2)])
    plan.track("/ethernet/PHY_RXD1", "F.Cu", w, [r("R510", 1), (60.15, r("R510", 1)[1])])
    y = u(58)[1]
    plan.track("/RMII_RXD0", "F.Cu", w, [u(58), (50.42, y), (50.55, y + JOG)]
               + walk([(50.55, y + JOG), (53.0 + JOG, y + JOG), (53.9, r("R509", 2)[1]), r("R509", 2)], True)[1:])
    plan.track("/ethernet/PHY_RXD0", "F.Cu", w, walk([r("R509", 1), (60.2, r("R509", 1)[1]), (60.5, r("R509", 1)[1] - 0.3), (60.5, 24.15)]))
    plan.track("/RMII_CRS_DV", "F.Cu", w, walk([u(57), (52.9, u(57)[1]), (54.585, 26.16), (54.585, 26.26), r("R511", 2)], True))
    plan.track("/ethernet/PHY_CRS_DV", "F.Cu", w, walk([r("R511", 1), (60.6, r("R511", 1)[1]), (60.9, r("R511", 1)[1] - 0.3), (60.9, 24.15)]))


# ---- management lines and reset ---------------------------------------------------------------------------
def mgmt(pad, plan):
    w = 0.1
    u = lambda n: pad("U1", n)
    # west via spot (x 43.55..45.0, y 13.9..16.25): pins 95, 94 go to B.Cu, pins 93, 92 to the inner layer
    v95, v94, v93, v92, g = (43.76, 15.95), (43.9, 15.25), (44.2, 14.65), (44.775, 14.65), (44.5, 14.1)
    plan.track("/ETH_MDIO", "F.Cu", w, [u(95), (43.775, 16.4), v95])
    plan.track("/ETH_PHY_RST_N", "F.Cu", w, [u(94), (44.15, 16.4), (44.15, 15.5), v94])
    plan.track("/RMII_TX_EN", "F.Cu", w, [u(92), (44.8, 16.4), (44.8, 14.675), v92])
    for net, v in (("/ETH_MDIO", v95), ("/ETH_PHY_RST_N", v94), ("/RMII_TX_EN", v92)):
        plan.via(net, *v, *VIA)
    plan.via("GND", *g, *GVIA)
    # band, north to south: TX_EN 14.25 and REF_CLK 15.15 on the inner layer, RST 15.55 and MDIO 15.95 on B.Cu; up
    # again in x 53.8..56.2
    te, te_g, md, rs = (54.1, 14.25), (54.7, 14.25), (54.9, 15.95), (55.6, 15.55)
    plan.track("/RMII_TX_EN", INNER, w, [v92, (45.175, 14.25), te])
    plan.track("/ETH_PHY_RST_N", "B.Cu", w, [v94, (44.2, 15.55), rs])
    plan.track("/ETH_MDIO", "B.Cu", w, [v95, (49.25, 15.95), (49.4, 15.8), (51.2, 15.8), (51.35, 15.95), md])   # 0.15 mm north past the DCDC group's VDD_HP via at (50.3, 16.23)
    for net, v in (("/RMII_TX_EN", te), ("/ETH_MDIO", md), ("/ETH_PHY_RST_N", rs)):
        plan.via(net, *v, *VIA)
    plan.via("GND", *te_g, *GVIA)
    # F.Cu east: RST 16.45, MDIO 16.95, TX_EN 17.45
    p5 = pin(pad, 5)
    plan.track("/RMII_TX_EN", "F.Cu", w, [te, (te[0], 17.45), (p5[0], 17.45), (p5[0], p5[1] - 0.25)])
    md2, rs2 = (60.8, 16.95), (61.4, 16.45)
    plan.track("/ETH_MDIO", "F.Cu", w, [md, (md[0], 16.95), md2])
    plan.track("/ETH_PHY_RST_N", "F.Cu", w, [rs, (rs[0], 16.45), rs2])
    plan.via("/ETH_MDIO", *md2, *VIA)
    plan.via("/ETH_PHY_RST_N", *rs2, *VIA)
    # RST: B.Cu east, up at the north-east corner, pull-down R513 and pin 32
    rs3 = (64.4, 20.2)
    plan.track("/ETH_PHY_RST_N", "B.Cu", w, [rs2, (rs3[0], rs2[1]), rs3])
    plan.via("/ETH_PHY_RST_N", *rs3, *VIA)
    p32, r513 = pin(pad, 32), pad("R513", 1)
    plan.track("/ETH_PHY_RST_N", "F.Cu", w, [rs3, (rs3[0] - 0.4, p32[1]), (p32[0] + 0.15, p32[1])])
    plan.track("/ETH_PHY_RST_N", "F.Cu", w, [rs3, (rs3[0], r513[1]), r513])
    # MDIO: B.Cu east and down the east side of the PHY, up south of pin 23, pull-up R512
    md3 = (62.85, 25.15)
    plan.track("/ETH_MDIO", "B.Cu", w, [md2, (63.9, 16.95), (63.9, 24.1), md3])
    plan.via("/ETH_MDIO", *md3, *VIA)
    p23, r512 = pin(pad, 23), pad("R512", 2)
    plan.track("/ETH_MDIO", "F.Cu", w, [md3, (p23[0], md3[1] - (md3[0] - p23[0])), (p23[0], p23[1] + 0.2)])
    plan.track("/ETH_MDIO", "F.Cu", w, [md3, (md3[0] + (r512[1] - md3[1]), r512[1]), r512])
    # MDC: pin 61 east between the TX and RX lines, down at (56.6, 23.6), B.Cu under the RX lines, up south of pin 22.
    # Its step to y 23.3 (past the long group's via at (53.95, 22.9)) lies east of C218 since 2026-12-14: RXD1 runs
    # beside it as far as the capacitor reaches
    mc1, mc2 = (56.6, 23.6), (62.25, 26.0)
    plan.track("/ETH_MDC", "F.Cu", w, [u(61), (53.2, u(61)[1]), (53.425, 23.3), (56.3, 23.3), mc1])
    plan.via("/ETH_MDC", *mc1, *VIA)
    plan.track("/ETH_MDC", "B.Cu", w, [mc1, (mc1[0], 24.45), (61.7, 24.45), (mc2[0], 25.0), mc2])
    plan.via("/ETH_MDC", *mc2, *VIA)
    p22 = pin(pad, 22)
    plan.track("/ETH_MDC", "F.Cu", w, [mc2, (p22[0], mc2[1] - 0.15), (p22[0], p22[1] + 0.2)])
    return v93, g


# ---- 50 MHz clock -----------------------------------------------------------------------------------------
def clock(pad, plan, v93, top):
    """REF_CLK: R506.2 -> V1 -> inner layer -> band -> V93 -> U1.93 (MAC); R506.2 -> V1 -> inner layer, meander ->
    Vd -> R507.1 (PHY). Returns (MAC length, PHY length) from R506 pad 2."""
    w, w_in = W50, W50_IN
    u93 = pad("U1", 93)
    r506_1, r506_2, r507_1, r507_2 = pad("R506", 1), pad("R506", 2), pad("R507", 1), pad("R507", 2)
    v1, vd = (r506_2[0], 23.25), (56.5, r507_1[1])
    plan.track("/ethernet/PHY_CLKO", "F.Cu", w, [(pin(pad, 14)[0] - 0.15, pin(pad, 14)[1]), r506_1])
    plan.track("/ethernet/PHY_CLKI", "F.Cu", w, [r507_2, (pin(pad, 10)[0] - 0.15, pin(pad, 10)[1])])
    plan.track(CLK, "F.Cu", 0.1, [r506_2, pad("R508", 2)])          # stub to the unfitted R508
    mac = plan.track(CLK, "F.Cu", w, [r506_2, v1])
    phy = mac
    mac += plan.track(CLK, "F.Cu", 0.1, [u93, (44.4, 16.4), (44.4, 14.85), v93])   # neck between the pins' tracks
    mac += plan.track(CLK, INNER, w_in, [v93, (44.45, 15.15), (60.0, 15.15), (60.0, v1[1]), v1])
    # meander: east along the bottom, up the east column, then west in 0.6 mm steps, last column down to Vd
    c0, c1, c2, c3, yb, k = 59.3, 58.7, 58.1, 57.5, 21.95, 0.2
    pts = [v1, (v1[0], 22.55 + k), (v1[0] + k, 22.55), (c0 - k, 22.55), (c0, 22.55 - k), (c0, top + k),
           (c0 - k, top), (c1 + k, top), (c1, top + k), (c1, yb - k), (c1 - k, yb), (c2 + k, yb), (c2, yb - k),
           (c2, top + k), (c2 - k, top), (c3 + k, top), (c3, top + k), (c3, vd[1] - k), (c3 - k, vd[1]), vd]
    phy += plan.track(CLK, INNER, w_in, pts)
    phy += plan.track(CLK, "F.Cu", w, [vd, r507_1])
    phy += length([r507_2, (pin(pad, 10)[0] - 0.15, pin(pad, 10)[1])])
    for net, v in ((CLK, v1), (CLK, vd), (CLK, v93)):
        plan.via(net, *v, *VIA)
    plan.via("GND", 56.62, 22.95, *GVIA)      # return via of V1
    plan.via("GND", 56.45, 20.4, *GVIA)       # return via of Vd
    return mac, phy


def build(pad):
    plan = route.Plan()
    pairs(pad, plan)
    data(pad, plan)
    v93, g = mgmt(pad, plan)
    # tune the meander top so that the PHY branch matches the MAC branch
    lo, hi = 15.7, 21.0
    for _ in range(40):
        mid = (lo + hi) / 2
        m, p = clock(pad, route.Plan(), v93, mid)
        lo, hi = (mid, hi) if p > m else (lo, mid)
    m, p = clock(pad, plan, v93, lo)
    print(f"  clock from R506.2: MAC {m:.3f} mm, PHY {p:.3f} mm, top {lo:.2f}")
    for x, y in ((60.84, 21.34), (62.16, 21.34), (60.84, 22.66), (62.16, 22.66)):   # exposed pad to In1
        plan.via("GND", x, y, *GVIA)
    # ISET (pin 25) to its resistor R502, 2.8 mm on F.Cu west of the PHY_3V3 via at (63.5, 23.85): the router left
    # it open in the run that first kept it off the inner layer (2026-12-14)
    plan.track("/ethernet/PHY_ISET", "F.Cu", 0.1, [pad("U7", 25), (63.15, 23.7), (63.15, 24.02), (64.02, 24.89), pad("R502", 1)])
    return plan
