"""Group eth: RMII and management lines from the ring's exits to the PHY U7, the PHY's
own parts with the crystal Y2, both Ethernet pairs from U7 through D501 to D604 / D605 and P1, and the lines to the
test pads east and north of the P4.

Drawn in full: pairs, test-pad lines, RMII hops, the PHY's west face with the RX series
parts, the 50 MHz clock (star at R506, both branches 40.75 mm from R506.2, the PHY branch's meander tuned by bisection),
the north bundle from the ring's exits (TX_EN, clock, RST, MDIO) with GND guards, the crystal Y2 block with its
keep-outs, the PHY's supplies (pins 13 and 31, REGOUT, ISET, the exposed pad's vias) and the management and strap lines.
ETH_REFCLK_ALT to R508 pad 1 (57.41, 7.85) and the supply test pads TP201, TP203, TP204, TP205, TP220 are drawn by
tools/crit/long.py.
"""
import math

import critical
import route
from critical import GAP, GAP_IN, GVIA, INNER, VIA, VIA_PITCH, W100, W100_IN
from route import bump, length, offset, walk

PLACE = {
    "D501": (67, 25.6, 270), "D604": (46.75, 57.29, 90), "D605": (37.75, 57.29, 90), "U7": (61.5, 22, 270),
    "R508": (56.9, 7.85, 180),
    # crystal face north of the PHY: Y2 north-east of pins 2/3, R504 in X2, the load capacitors off the
    # crystal's pads, the COL pull-up up the west side, the TXER pull-down east
    "Y2": (64.81, 16.79, 90), "R504": (62.4, 16.2, 90), "C508": (63.96, 13.57, 90), "C507": (67.68, 17.89, 0),
    "R514": (61.5, 13.9, 270), "R518": (67.6, 19.5, 0),
    # supplies: pin 31's 100 nF between RST and the TX pair, REGOUT's 100 nF in the pocket between the pairs and its
    # 10 uF east of the TX pair (B.Cu hop), ISET's resistor at pin 25; the two 10 uF bulk parts on the planes
    "C501": (65.3, 20.85, 0), "C506": (67.0, 23.4, 270), "C505": (69.4, 22.9, 270), "R502": (64.75, 24.0, 270),
    "C502": (71.2, 14.5, 90), "C504": (54.6, 15.9, 0),
    # management and straps: RST pull-down at RST's via, MDIO pull-up at MDIO's via, CRS and RXER pull-ups south
    "R513": (70.4, 20.2, 0), "R512": (63.6, 26.2, 90), "R515": (61.3, 27.9, 90), "R516": (62.45, 27.9, 90),
    # west face: CLKO's series part, the AD0 pull-up across pins 11 and 13, pin 13's 100 nF, the AD3
    # pull-down north of the PHY, the RX series parts in a column west of the south face, TXD1's test pad
    "R506": (57.78, 23.85, 180), "R517": (58.24, 21.75, 90), "C503": (57.1, 22.2, 270), "R519": (59.6, 17.6, 90),
    "R510": (57.78, 24.99, 180), "R509": (57.78, 26.11, 180), "R511": (57.78, 27.23, 180), "TP207": (56.3, 18.0, 0),
    "TP203": (59.6, 29.1, 0),     # VDD_PSRAM test pad (hand-drawn line, tools/crit/long.py), clear of R511
    # test pads east of the P4, ordered along their column x 51.6 so that the bundle peels off without a crossing
    "TP216": (51.6, 35.6, 0), "TP217": (51.6, 37.8, 0), "TP218": (51.6, 40.0, 0), "TP219": (51.6, 42.2, 0),
    "TP208": (51.6, 44.4, 0), "TP209": (51.6, 46.6, 0), "TP210": (51.6, 48.8, 0),
}
ZONES = []
NO_VIA = []           # over the In2 lanes (0.3 mm beyond the tracks): the autorouter puts no via there
VIA_IN_PAD = [(tp, "1") for tp in ("TP216", "TP217", "TP218", "TP219", "TP208", "TP209", "TP210", "TP220")]
VIA_IN_PAD += [("U7", "33")]          # the exposed pad's five GND vias (EP_VIAS)
# Crystal Y2 with R504, C507, C508 (contract: nothing of another net under it or within 0.3 mm of its nets, no via on
# them): no router track on F.Cu, no router via, no track on B.Cu over the block; no In2 copper under the body. The
# block's own GND vias stand outside the body (In2 box) and are allowed by the B.Cu box (NO_TRACK keeps vias).
XTAL_BLOCK = (61.8, 12.2, 68.7, 19.3)
NO_F = [XTAL_BLOCK]
NO_VIA += [XTAL_BLOCK]
NO_TRACK = [("B.Cu", XTAL_BLOCK)]
NO_IN = [(63.4, 14.9, 66.2, 18.7)]
# The 50 MHz clock's MAC column, its guard and the PHY branch's meander on B.Cu (x 55.8..58.75, y 8.25..20.45): no
# router via between them (one fits between the last two legs and would cut the In4 reference under both)
NO_VIA += [(55.4, 8.1, 59.1, 20.0)]

TX, RX = ("/ETH_TX_P", "/ETH_TX_N"), ("/ETH_RX_P", "/ETH_RX_N")
P_OUT, P_IN = W100 + GAP, W100_IN + GAP_IN          # pair pitch on F.Cu and on In2.Cu

# ---- Ethernet pairs ------------------------------------------------------------------------------------------
# Lanes on In2.Cu (contract E1): south in x 59.3..61.7, west in y 53.55..55.25 (RX alone west of x 43.0, y up to 54.35).
X_RX, X_TX = 59.9, 61.1          # centre lines of the run south
Y_RX, Y_TX = 53.93, 54.93        # centre lines of the run west
Y_RX_D, Y_TX_D = 27.45, 28.45    # centre lines of the run west from D501 to the strip (In2.Cu, inside region E2)
Y_VIA_D = 26.8                   # via pairs right after D501 (south row at y 26.017)
Y_VIA_A = 55.6                   # via pairs north of D604 / D605 (spots y 55.1..56.05)
X_VIA_TX, X_VIA_RX = 46.0, 37.25  # centres of the via pairs at the arrays
R45 = 0.4                        # 45-degree corner of a lane centre line

# NO_VIA over the pairs' In2 lanes, 0.3 mm beyond the tracks (fixed: tools/critical.py reads it once at import)
_E = GAP_IN / 2 + W100_IN + 0.3
NO_VIA += [(x - P_IN / 2 - _E, 27.0, x + P_IN / 2 + _E, 55.25) for x in (X_RX, X_TX)]
NO_VIA += [(x0, y - P_IN / 2 - _E, 61.7, y + P_IN / 2 + _E) for y, x0 in ((Y_RX, X_VIA_RX - 0.6), (Y_TX, X_VIA_TX - 0.6))]
NO_VIA += [(59.2, y - P_IN / 2 - _E, x1 + P_IN / 2 + _E, y + P_IN / 2 + _E) for y, x1 in ((Y_RX_D, 66.25), (Y_TX_D, 67.75))]


def corner_path(pts, r=R45):
    """Axis-parallel waypoints -> the same path with every corner cut by a 45-degree piece of r on each leg."""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
        v = ((c[0] - b[0]) / math.dist(b, c), (c[1] - b[1]) / math.dist(b, c))
        out += [(b[0] - u[0] * r, b[1] - u[1] * r), (b[0] + v[0] * r, b[1] + v[1] * r)]
    return route.clean(out + [pts[-1]])


def pair_lines(centre, P, N, pitch, bumps=None):
    """P left of travel, N right. bumps = (net, extra mm, segment index, n): n small bumps on that line's segment,
    away from the partner, that add `extra`."""
    lines = {P: offset(centre, pitch / 2), N: offset(centre, -pitch / 2)}
    if bumps and bumps[1] > 1e-4:
        net, extra, seg, n = bumps
        side = 1 if net == P else -1
        pts = lines[net]
        s, e = pts[seg], pts[seg + 1]
        cuts = [(s[0] + (e[0] - s[0]) * k / n, s[1] + (e[1] - s[1]) * k / n) for k in range(n + 1)]
        lines[net] = pts[:seg] + [q for u, v in zip(cuts, cuts[1:]) for q in bump(u, v, extra / n, side, 0.25)] + pts[seg + 2:]
    return lines


def draw_pair(pad, plan, nets, extra):
    """One pair U7 -> D501 -> In2 -> array -> P1. Returns {net: copper length pad to pad along the drawn path}."""
    P, N = nets
    tx = nets == TX
    u7 = {TX[0]: 30, TX[1]: 29, RX[0]: 27, RX[1]: 26}
    d_in = {TX[0]: 1, TX[1]: 2, RX[0]: 4, RX[1]: 5}            # D501 north row; the south row is 11 - n
    arr = "D604" if tx else "D605"
    p1 = {TX[0]: "a2", TX[1]: "a3", RX[0]: "a5", RX[1]: "a6"}
    got = {P: 0.0, N: 0.0}

    def track(net, layer, w, pts):
        got[net] += plan.track(net, layer, w, pts)

    # F.Cu: U7 east pins -> east -> south into D501's north row
    y0 = (pad("U7", u7[P])[1] + pad("U7", u7[N])[1]) / 2
    xs = (pad("D501", d_in[P])[0] + pad("D501", d_in[N])[0]) / 2
    yd = pad("D501", d_in[P])[1]
    x0 = 64.25
    centre = corner_path([(x0, y0), (xs, y0), (xs, yd - 0.85)])
    lines = pair_lines(centre, P, N, P_OUT, extra.get("F"))
    for net in (P, N):
        a = pad("U7", u7[net])
        s = lines[net][0]
        fan = [a, (s[0] - abs(s[1] - a[1]), a[1]), s]
        e = lines[net][-1]
        q = pad("D501", d_in[net])
        tail = [e, (q[0], e[1] + abs(q[0] - e[0])), q]
        track(net, "F.Cu", W100, fan + lines[net][1:] + tail[1:])
        q2 = pad("D501", 11 - d_in[net])
        track(net, "F.Cu", W100, [q, q2])                               # flow-through
    # down to In2 right after D501
    cv = (xs, Y_VIA_D)
    for net, k in ((P, 1), (N, -1)):            # travelling south: P (left) is east
        q2 = pad("D501", 11 - d_in[net])
        v = (cv[0] + k * VIA_PITCH / 2, cv[1])
        track(net, "F.Cu", W100, [q2, (q2[0], v[1] - abs(v[0] - q2[0])), v])
    ends = critical.change(plan, P, N, cv, (0, 1), None, (INNER, W100_IN, GAP_IN))
    q = ends[1]
    for net, k in ((P, 1), (N, -1)):
        got[net] += math.dist((cv[0] + k * VIA_PITCH / 2, cv[1]), (q[0] + k * P_IN / 2, q[1]))
    # In2: south, west to the strip, south in the strip, west in the strip, south into the via spot
    yw, xl, yl, xv = (Y_TX_D, X_TX, Y_TX, X_VIA_TX) if tx else (Y_RX_D, X_RX, Y_RX, X_VIA_RX)
    cva = (xv, Y_VIA_A)
    qa = (cva[0], cva[1] - (VIA_PITCH - W100_IN - GAP_IN) / 2)
    centre = corner_path([q, (q[0], yw), (xl, yw), (xl, yl), (xv, yl), qa])
    lines = pair_lines(centre, P, N, P_IN, extra.get("I"))
    for net in (P, N):
        track(net, INNER, W100_IN, lines[net])
    critical.change(plan, P, N, cva, (0, 1), (INNER, W100_IN, GAP_IN), None)
    for net, k in ((P, 1), (N, -1)):
        got[net] += math.dist((qa[0] + k * P_IN / 2, qa[1]), (cva[0] + k * VIA_PITCH / 2, cva[1]))
    # F.Cu: via -> array north row (pads 10, 9) -> through -> south row (1, 2) -> P1 row a
    a_in = {P: 9, N: 10}
    a_out = {P: 2, N: 1}
    for net, k in ((P, 1), (N, -1)):
        v = (cva[0] + k * VIA_PITCH / 2, cva[1])
        t = pad(arr, a_in[net])
        track(net, "F.Cu", W100, [v, (v[0], t[1] - 0.45 - abs(t[0] - v[0])), (t[0], t[1] - 0.45), t])
        o = pad(arr, a_out[net])
        track(net, "F.Cu", W100, [t, o])
        c = pad("P1", p1[net])
        y1 = o[1] + 0.3
        track(net, "F.Cu", W100, [o, (o[0], y1), (c[0], y1 + abs(c[0] - o[0])), c])
    # ground vias beside the via pairs (check_layout G4: within 1.0 mm)
    return got


def pair_grounds(pad, plan):
    # at D501: west of RX, between the pairs (also joins D501's GND pads 3 and 8), east of TX
    for x, y in ((65.35, Y_VIA_D), (67.0, 27.45), (68.65, Y_VIA_D)):
        plan.via("GND", x, y, *GVIA)
    plan.track("GND", "F.Cu", 0.15, [pad("D501", 3), pad("D501", 8), (67.0, 27.45)])
    # at the arrays: GND via west of each pair and one that holds the array's GND pads 3 and 8
    for arr, xv in (("D604", X_VIA_TX), ("D605", X_VIA_RX)):
        gw = (xv - VIA_PITCH / 2 - 0.6, Y_VIA_A)
        ge = (xv + VIA_PITCH / 2 + 0.5, Y_VIA_A + 0.25)
        plan.via("GND", *gw, *GVIA)
        plan.via("GND", *ge, *GVIA)
        g8, g3 = pad(arr, 8), pad(arr, 3)
        plan.track("GND", "F.Cu", 0.15, [g3, g8, (g8[0], g8[1] - 0.45), ge])


def pairs(pad, plan):
    for nets in (TX, RX):
        trial = draw_pair(pad, route.Plan(), nets, {})
        d = trial[nets[0]] - trial[nets[1]]
        short = nets[1] if d > 0 else nets[0]
        extra = {"I": (short, abs(d), 4, 6)}         # bumps on the run south in the strip (segment 4 of the In2 line)
        got = draw_pair(pad, plan, nets, extra)
        print(f"  {nets[0]} {got[nets[0]]:.3f} mm, {nets[1]} {got[nets[1]]:.3f} mm (untuned difference {d:+.3f})")
    pair_grounds(pad, plan)


# ---- East exits of the ring (B.Cu, heading east, at x 52.3) ---------------------------------------------------
XE = 52.3
G26, G27, G32, G33, G36 = ("/p4-core/TP_GPIO" + n for n in ("26", "27", "32", "33", "36"))
UTXD, URXD = "/p4-core/UART0_TXD", "/p4-core/UART0_RXD"
EXIT_E = {URXD: 19.00, UTXD: 19.98, G36: 20.83, "/RMII_TXD1": 21.80, "/RMII_TXD0": 22.25, G33: 22.45, G32: 23.15,
          "/ETH_MDC": 23.37, "/RMII_RXD1": 24.07, "/RMII_RXD0": 24.27, "/RMII_CRS_DV": 25.01, G27: 25.21, G26: 25.90}
TP_OF = {G26: "TP216", G27: "TP217", G32: "TP218", G33: "TP219", G36: "TP208", UTXD: "TP209", URXD: "TP210"}
# Layer changes of the RMII lines right after the exits (B.Cu -> F.Cu), so that the test-pad lines cross them on B.Cu
HOP = {"/RMII_TXD1": (52.75, 21.80), "/RMII_TXD0": (53.35, 21.95), "/ETH_MDC": (52.80, 23.62),
       "/RMII_RXD1": (54.00, 23.90), "/RMII_RXD0": (53.35, 24.70), "/RMII_CRS_DV": (52.80, 25.01)}
HOP_GND = [(53.35, 21.25), (53.40, 23.62), (53.60, 25.30)]     # check_layout G4: a GND via within 1.0 mm of each hop
# RXD0's via stands 0.63 mm south of RXD1's line: the In4 copper between its hole and the hole of the GND via
# (53.40, 23.62) stays wider than the zone's 0.2 mm minimum, so RXD1 keeps its reference up to its own via (G5).
Y_JOG = 25.6                    # the five northern test-pad lines step west into the column below the hops
W_TP = 0.1


def tp_lines(pad, plan):
    """The seven test-pad lines on B.Cu: G26 and G27 turn south at the exits, the five northern lines run east past
    the hops, turn south at x 54.4..55.2 and step west into the column x 52.7..53.5; each ends on a via in its pad."""
    r = 0.2
    col = {G26: 52.3, G27: 52.5}
    upper = [G32, G33, G36, UTXD, URXD]
    for k, net in enumerate(upper):
        col[net] = 52.7 + 0.2 * k
    paths = {}
    paths[G26] = [(XE, EXIT_E[G26])]
    paths[G27] = [(XE, EXIT_E[G27]), (52.5, EXIT_E[G27] + 0.2)]
    for k, net in enumerate(upper):
        xs, yj = 54.4 + 0.2 * k, Y_JOG + 0.2 * (math.sqrt(2) - 1) * k
        y = EXIT_E[net]
        paths[net] = [(XE, y), (xs - r, y), (xs, y + r), (xs, yj), (col[net], yj + xs - col[net])]
    # down the column; each line peels off west into its pad's via, the remaining lines move west after TP219
    late = {G36: 52.1, UTXD: 52.3, URXD: 52.5}
    for net in [G26, G27] + upper:
        tp = pad(TP_OF[net], 1)
        x = paths[net][-1][0]
        pts = paths[net]
        if net in late:           # staggered starts keep 0.2 mm between the parallel 45-degree pieces
            y0 = pad("TP219", 1)[1] + 0.45 + 0.2 * (math.sqrt(2) - 1) * list(late).index(net)
            pts = pts + [(x, y0), (late[net], y0 + x - late[net])]
            x = late[net]
        pts = pts + [(x, tp[1] - (x - tp[0])), tp]
        plan.track(net, "B.Cu", W_TP, pts)
        plan.via(net, *tp, *GVIA)


def hops(pad, plan):
    """B.Cu stubs from the exits to the hop vias, the hop vias and their GND vias."""
    stub = {"/RMII_TXD1": [(XE, 21.80)], "/RMII_TXD0": [(XE, 22.25), (53.05, 22.25)],
            "/ETH_MDC": [(XE, 23.37), (52.55, 23.62)], "/RMII_RXD1": [(XE, 24.07), (53.83, 24.07)],
            "/RMII_RXD0": [(XE, 24.27), (52.92, 24.27)], "/RMII_CRS_DV": [(XE, 25.01)]}
    for net, pts in stub.items():
        plan.track(net, "B.Cu", W_TP, pts + [HOP[net]])
        plan.via(net, *HOP[net], *(GVIA if net == "/ETH_MDC" else VIA))
    for x, y in HOP_GND:
        plan.via("GND", x, y, *GVIA)


# ---- West face of the PHY and its south-west corner (F.Cu, from the hops on) ---------------------------------
TXD1_Y, TXD0_Y = 19.15, 19.55    # the TX data lines' run east to the north-west corner, north of the clock's star via
TXD0_X = 59.3                    # TXD0 comes down into pin 9 from the north
X_STUB = 56.2                    # the clock's common stub from R506.2 north to V1 (F.Cu); the MAC column (B.Cu)
V1 = (X_STUB, 20.15)             # star via: MAC branch north on B.Cu, PHY branch east into its meander (B.Cu)
V1_GND = (55.6, 20.5)
V2 = (58.75, 20.45)              # the PHY branch comes up here and enters pin 10 on F.Cu
V2_GND = (58.3, 20.0)
MDC_V1 = (55.65, 24.1)           # MDC goes down to B.Cu here, passes under the RX lines
AD3_V = ((58.97, 21.8), (59.4, 18.6))       # AD3 down at pin 12, B.Cu north under pins 9..11 (0.65 mm from the
                                            # clock meander's last leg), up beside R519
V_3V3_13, V_GND_503, V_GND_519 = (56.6, 21.3), (56.6, 23.0), (59.6, 16.45)
W_3V3 = 0.2


def west(pad, plan):
    """TXD1 and TXD0 from their hops to the north-west corner (TXD1 with its test pad), the RX lines through their
    series parts into the south face, MDC to its via, CLKO to R506, the AD0 pull-up across pins 11 and 13, pin 13's
    100 nF and 3V3 via, AD3 by B.Cu to its pull-down north of the PHY."""
    w, c = W_TP, 0.2
    u = lambda n: pad("U7", n)
    h1, h0 = HOP["/RMII_TXD1"], HOP["/RMII_TXD0"]
    p8, p9 = u(8), u(9)
    plan.track("/RMII_TXD1", "F.Cu", w, [h1, (h1[0], TXD1_Y + c), (h1[0] + c, TXD1_Y), (p8[0] - c, TXD1_Y),
                                         (p8[0], TXD1_Y + c), p8])
    tp = pad("TP207", 1)
    plan.track("/RMII_TXD1", "F.Cu", w, [(tp[0], TXD1_Y), tp])
    xa = 53.8                    # east of the hops' GND via (53.35, 21.25)
    plan.track("/RMII_TXD0", "F.Cu", w, [h0, (xa, h0[1] - (xa - h0[0])), (xa, TXD0_Y + c), (xa + c, TXD0_Y),
                                         (TXD0_X - c, TXD0_Y), (TXD0_X, TXD0_Y + c), (TXD0_X, p9[1]), p9])
    # RX lines: hop -> 45 degrees -> east to the series part's west pad; east pad -> east -> north into the pin
    rx = (("/RMII_RXD1", "/ethernet/PHY_RXD1", "R510", 17), ("/RMII_RXD0", "/ethernet/PHY_RXD0", "R509", 18),
          ("/RMII_CRS_DV", "/ethernet/PHY_CRS_DV", "R511", 19))
    east = {"/RMII_RXD0": 0.4}   # RXD0 first east, clear of the GND via (53.60, 25.30) between it and CRS_DV
    for mac, phy, ref, pin in rx:
        h, a, b, p = HOP[mac], pad(ref, 2), pad(ref, 1), u(pin)
        h2 = (h[0] + east.get(mac, 0.0), h[1])
        plan.track(mac, "F.Cu", w, [h, h2, (h2[0] + (a[1] - h2[1]), a[1]), a])
        plan.track(phy, "F.Cu", w, [b, (p[0] - 0.4, b[1]), (p[0], b[1] - 0.4), p])
    # MDC: north past the hops' GND via (53.40, 23.62), east, down to B.Cu
    hm = HOP["/ETH_MDC"]
    plan.track("/ETH_MDC", "F.Cu", w, [hm, (hm[0] + 0.35, hm[1] - 0.35), (MDC_V1[0] - 0.35, hm[1] - 0.35),
                                       (MDC_V1[0], hm[1]), MDC_V1])
    plan.via("/ETH_MDC", *MDC_V1, *GVIA)
    # CLKO: pin 14 -> west -> south past R517 -> R506's east pad
    p14, r1 = u(14), pad("R506", 1)
    xc = 58.9
    plan.track("/ethernet/PHY_CLKO", "F.Cu", w, [p14, (xc, p14[1]), (xc, r1[1] - 0.3), (xc - 0.3, r1[1]), r1])
    # AD0 into R517's north pad; pin 13's 3V3 into R517's south pad, on to C503's 3V3 pad and the 3V3 via
    r517_2, r517_1, c1, c2 = pad("R517", 2), pad("R517", 1), pad("C503", 1), pad("C503", 2)
    plan.track("/ethernet/PHY_AD0", "F.Cu", w, [u(11), (r517_2[0] + 0.16, u(11)[1]), r517_2])
    plan.track("3V3", "F.Cu", W_3V3, [u(13), (r517_1[0] + 0.16, u(13)[1]), r517_1])
    plan.track("3V3", "F.Cu", W_3V3, [r517_1, (c1[0] + (r517_1[1] - c1[1]), r517_1[1]), c1])
    plan.track("3V3", "F.Cu", W_3V3, [c1, (V_3V3_13[0], c1[1] - 0.18), V_3V3_13])
    plan.via("3V3", *V_3V3_13, *VIA)
    plan.track("GND", "F.Cu", W_3V3, [c2, (V_GND_503[0] + 0.21, c2[1]), V_GND_503])
    plan.via("GND", *V_GND_503, *GVIA)
    # AD3: via beside pin 12, B.Cu north, up beside R519 (pull-down), R519's GND via
    va, vb = AD3_V
    r519_1, r519_2 = pad("R519", 1), pad("R519", 2)
    plan.track("/ethernet/PHY_AD3", "F.Cu", w, [u(12), va])
    plan.via("/ethernet/PHY_AD3", *va, *GVIA)
    plan.track("/ethernet/PHY_AD3", "B.Cu", w, [va, (vb[0], va[1] - (vb[0] - va[0])), vb])
    plan.via("/ethernet/PHY_AD3", *vb, *GVIA)
    plan.track("/ethernet/PHY_AD3", "F.Cu", w, [vb, (r519_1[0], vb[1] - (r519_1[0] - vb[0])), r519_1])
    plan.track("GND", "F.Cu", 0.15, [r519_2, V_GND_519])
    plan.via("GND", *V_GND_519, *GVIA)


# ---- North exits of the ring and the 50 MHz clock ------------------------------------------------------------
# The ring's lines leave north on B.Cu at y 11.9 (x 43.3 MDIO, 43.5 RST, 43.7 REF_CLK, 43.9 TX_EN at 0.2 mm pitch;
# TP_GPIO53 at 43.1 is long.py's and goes on north to TP220). They spread in a staircase inside the N3 box and just
# east of it (no via there: the north group's rule for x 42.9..47.1, y 6.5..12.9), so that the clock runs 0.7 mm from
# TX_EN and RST after 0.7 mm (IP101G DS p.55: no signal parallel to the clock), then east north of the ring's GND via
# (51.35, 8.9) and south of (49.495, 6.25). From x 49.2 a GND guard runs on each side of the clock (west vias on the
# ring's F.Cu GND track). The guards' east vias stand 1.2 mm and more from the lines' own vias: a via's hole in the
# In4 plane (radius 0.39 to 0.45 mm on this board) is cut by a line 0.35 mm beside it over 0.35 mm, and two such cuts
# in a row make a gap over 0.5 mm (check_layout G5). TX_EN goes up to F.Cu before the clock turns south.
CLK = "/RMII_REF_CLK"
STAIR = {    # B.Cu from the exit to the start of the run east
    "/RMII_TX_EN": [(43.9, 11.9), (44.1, 11.7), (45.1, 11.7), (45.3, 11.5), (45.3, 8.75), (45.5, 8.55)],
    CLK: [(43.7, 11.9), (43.7, 11.2), (43.9, 11.0), (44.4, 11.0), (44.6, 10.8), (44.6, 8.05), (44.8, 7.85)],
    "/ETH_PHY_RST_N": [(43.5, 11.9), (43.5, 10.6), (43.9, 10.2), (43.9, 7.35), (44.1, 7.15)],
    "/ETH_MDIO": [(43.3, 11.9), (43.3, 7.15), (43.5, 6.95)],
}
Y_G2, Y_G1 = 8.2, 7.5            # guards: G2 between TX_EN and the clock, G1 between the clock and RST
X_GW = 49.2                      # the guards' west vias, on the ring's F.Cu GND track (x 49.2, y 6.25..8.5)
G2_E, G1_E = (53.0, 8.2), (54.3, 7.5)       # G1_E east of L201 pad 1 (F.Cu x .. 53.9)
TXEN_V, TXEN_G = (54.8, 8.55), (54.5, 9.35)      # TX_EN's via (east of L201's pads) and its GND via
X_TXEN, Y_TXEN = 60.9, 9.05      # TX_EN's way on F.Cu: east at Y_TXEN, south at X_TXEN to pin 5
ALT_T, ALT_G = (55.8, 7.85), (55.8, 8.6)         # via on the MAC branch: F.Cu stub east to R508 (not fitted)
COL_G = [(55.8, 13.0), (55.8, 17.3)]               # stitching vias of the guard beside the MAC column
RING_CLK = 7.835                 # the ring's REF_CLK copper from U1.93 to its exit (43.7, 11.9), measured on the board
X_RE = {"/ETH_PHY_RST_N": 69.35, "/ETH_MDIO": 69.85}   # RST and MDIO turn south east of the crystal
RST_V = (69.35, 20.2)            # RST up to F.Cu, west to pin 32; R513 east of the via
MDIO_V, Y_MDIO = (63.6, 25.0), 25.0   # MDIO on B.Cu west under the pair region, up beside R512
# PHY branch meander on B.Cu north of the west face: legs at these x (up, down, up, down), bottom turn at Y_MB
LEGS = (56.75, 57.3, 57.85, 58.75)
Y_MB = 19.4


def bundle(pad, plan):
    """The four lines from the north exits east; the guards; TX_EN up to F.Cu and on to pin 5; R508's stub.
    Returns the clock's B.Cu length from the exit to the MAC column's top (X_STUB, ALT_T y + 0.4)."""
    w, c = W_TP, 0.2
    got = 0.0
    for net, pts in STAIR.items():
        y = pts[-1][1]
        if net == CLK:
            got += plan.track(net, "B.Cu", w, pts + [ALT_T, (X_STUB, y + (X_STUB - ALT_T[0]))])
        elif net == "/RMII_TX_EN":
            plan.track(net, "B.Cu", w, pts + [TXEN_V])
        else:
            xe = X_RE[net]
            tail = [RST_V] if net == "/ETH_PHY_RST_N" else [(xe, Y_MDIO - c), (xe - c, Y_MDIO), MDIO_V]
            plan.track(net, "B.Cu", w, pts + [(xe - c, y), (xe, y + c)] + tail)
    for y, east in ((Y_G2, G2_E), (Y_G1, G1_E)):
        plan.track("GND", "B.Cu", w, [(X_GW, y), east])
        plan.via("GND", X_GW, y, *GVIA)
        plan.via("GND", *east, *GVIA)
    plan.via("/RMII_TX_EN", *TXEN_V, *VIA)
    plan.via("GND", *TXEN_G, *GVIA)
    p5 = pad("U7", 5)
    d = Y_TXEN - TXEN_V[1]
    plan.track("/RMII_TX_EN", "F.Cu", w, [TXEN_V, (TXEN_V[0] + d, Y_TXEN), (X_TXEN - c, Y_TXEN), (X_TXEN, Y_TXEN + c),
                                          (X_TXEN, p5[1] - 0.8), (p5[0], p5[1] - 0.4), p5])
    plan.via(CLK, *ALT_T, *VIA)
    plan.via("GND", *ALT_G, *GVIA)
    # GND guard west of the MAC column (x X_STUB, B.Cu), 0.4 mm from it, from ALT_T's GND via south, stitched
    plan.track("GND", "B.Cu", w, [ALT_G, (ALT_G[0], COL_G[-1][1])])
    for v in COL_G:
        plan.via("GND", *v, *GVIA)
    plan.track(CLK, "F.Cu", w, [ALT_T, pad("R508", 2)])
    return got


def clock(pad, plan, top):
    """R506.2 -> V1 (F.Cu stub, common to both branches); MAC: V1 -> B.Cu north -> bundle -> ring; PHY: V1 -> B.Cu
    meander (legs from Y_MB up to `top`) -> V2 -> F.Cu -> pin 10. Returns (MAC, PHY) from R506 pad 2 in mm."""
    w, c = W_TP, 0.2
    r2, p10 = pad("R506", 2), pad("U7", 10)
    stub = plan.track(CLK, "F.Cu", w, [r2, (X_STUB + c, r2[1]), (X_STUB, r2[1] - c), V1])
    plan.via(CLK, *V1, *VIA)
    mac = stub + bundle(pad, plan) + RING_CLK
    mac += plan.track(CLK, "B.Cu", w, [(X_STUB, ALT_T[1] + (X_STUB - ALT_T[0])), V1])
    l1, l2, l3, l4 = LEGS
    pts = [V1, (l1 - 0.3, V1[1]), (l1, V1[1] - 0.3), (l1, top + c), (l1 + c, top), (l2 - c, top), (l2, top + c),
           (l2, Y_MB - c), (l2 + c, Y_MB), (l3 - c, Y_MB), (l3, Y_MB - c), (l3, top + c), (l3 + c, top),
           (l4 - c, top), (l4, top + c), V2]
    phy = stub + plan.track(CLK, "B.Cu", w, pts)
    plan.via(CLK, *V2, *VIA)
    phy += plan.track(CLK, "F.Cu", w, [V2, (V2[0], p10[1] - 0.25), (V2[0] + 0.25, p10[1]), p10])
    for v in (V1_GND, V2_GND):
        plan.via("GND", *v, *GVIA)
    return mac, phy


def tuned_clock(pad, plan):
    lo, hi = 9.0, 18.0          # meander top: lower y = longer PHY branch
    for _ in range(40):
        mid = (lo + hi) / 2
        m, p = clock(pad, route.Plan(), mid)
        lo, hi = (mid, hi) if p > m else (lo, mid)
    m, p = clock(pad, plan, hi)
    print(f"  clock from R506.2: MAC {m:.3f} mm, PHY {p:.3f} mm (difference {p - m:+.3f}), meander top y {hi:.3f}")


# ---- Crystal, supplies, management (north, east and south faces) ---------------------------------------------
EP_VIAS = [(60.84, 21.34), (62.16, 21.34), (60.84, 22.66), (62.16, 22.66), (61.5, 22.0)]
XTAL_GND = {4: (63.0, 17.89), 2: (66.65, 15.69)}        # Y2's GND pads -> vias outside the body
V_C508, V_C507, V_R514 = (63.96, 12.4), (68.85, 17.89), (61.5, 12.7)
V_R518, V_C501_3, V_C501_G = (68.8, 19.5), (64.2, 20.85), (66.45, 20.85)
V_C506, VR1, VR2, V_C505 = (67.0, 24.5), (65.2, 22.2), (69.4, 21.2), (69.4, 24.4)
V_R502, V_R513 = (65.45, 24.51), (71.6, 20.2)
V_R512, V_R515 = (64.45, 26.6), (61.875, 29.05)     # clear of the RX lane on In2 (y 27.30..27.60)
V_C502 = ((71.2, 16.2), (71.2, 12.8))
V_C504 = ((53.825, 15.0), (55.375, 15.0))
MDC_V2 = (62.1, 24.75)           # MDC back up to F.Cu under pin 22
Y_RST = 20.2


def crystal(pad, plan):
    """X2 north to R504, XO east to the crystal, XI round the crystal's south side; load capacitors; COL north to
    R514 at x 61.5 (0.5 mm from X2), TXER east at y 19.5 (0.35 mm from XI) to R518."""
    w, c = W_TP, 0.2
    u = lambda n: pad("U7", n)
    p2, p3, r1, r2 = u(2), u(3), pad("R504", 1), pad("R504", 2)
    y1, y3, y4, y2 = pad("Y2", 1), pad("Y2", 3), pad("Y2", 4), pad("Y2", 2)
    plan.track("/ethernet/PHY_X2", "F.Cu", w, [p3, (p3[0], r1[1] + 0.6), (r1[0], r1[1] + 0.3), r1])
    plan.track("/ethernet/PHY_XO", "F.Cu", w, [r2, y3])
    plan.track("/ethernet/PHY_XO", "F.Cu", w, [y3, pad("C508", 1)])
    yx = 19.05
    plan.track("/ethernet/PHY_XI", "F.Cu", w, [p2, (p2[0], yx + c), (p2[0] + c, yx), (y1[0] - c, yx), (y1[0], yx - c), y1])
    plan.track("/ethernet/PHY_XI", "F.Cu", w, [y1, pad("C507", 1)])
    for n, v in XTAL_GND.items():
        plan.track("GND", "F.Cu", 0.3, [pad("Y2", n), v])
        plan.via("GND", *v, *GVIA)
    for ref, v in (("C508", V_C508), ("C507", V_C507), ("R518", V_R518)):
        plan.track("GND", "F.Cu", 0.2, [pad(ref, 2), v])
        plan.via("GND", *v, *GVIA)
    # COL: pin 4 -> north-west -> x 61.5 -> R514 pad 2; R514 pad 1 -> 3V3 via
    p4, xc = u(4), pad("R514", 2)[0]
    plan.track("/ethernet/PHY_COL", "F.Cu", w, [p4, (p4[0], 19.7), (xc, 19.7 - (p4[0] - xc)), pad("R514", 2)])
    plan.track("3V3", "F.Cu", 0.2, [pad("R514", 1), V_R514])
    plan.via("3V3", *V_R514, *VIA)
    # TXER: pin 1 -> east at y 19.5 -> R518 pad 1
    p1, t = u(1), pad("R518", 1)
    plan.track("/ethernet/PHY_TXER", "F.Cu", w, [p1, (p1[0], t[1] + 0.25), (p1[0] + 0.25, t[1]), t])


def supplies(pad, plan):
    """Pin 31 -> C501 and a 3V3 via; REGOUT (pin 28) east in the strip between the pairs to C506 in the pocket, a B.Cu
    hop to C505; ISET (pin 25) -> R502; the exposed pad's GND vias; the bulk 10 uF C502 and C504 on the planes."""
    u = lambda n: pad("U7", n)
    p31, c1, c2 = u(31), pad("C501", 1), pad("C501", 2)
    plan.track("3V3", "F.Cu", 0.2, [p31, (c1[0], p31[1])])
    plan.via("3V3", *V_C501_3, *VIA)
    plan.track("GND", "F.Cu", 0.2, [c2, V_C501_G])
    plan.via("GND", *V_C501_G, *GVIA)
    p28, r6 = u(28), pad("C506", 1)
    plan.track("/ethernet/PHY_REGOUT", "F.Cu", 0.2, [p28, (r6[0] - 0.2, p28[1]), (r6[0], p28[1] + 0.2), r6])
    plan.via("/ethernet/PHY_REGOUT", *VR1, *VIA)
    plan.track("/ethernet/PHY_REGOUT", "B.Cu", 0.2, [VR1, (VR2[0] - (VR1[1] - VR2[1]), VR1[1]), VR2])
    plan.via("/ethernet/PHY_REGOUT", *VR2, *VIA)
    plan.track("/ethernet/PHY_REGOUT", "F.Cu", 0.2, [VR2, pad("C505", 1)])
    for ref, v in (("C506", V_C506), ("C505", V_C505)):
        plan.track("GND", "F.Cu", 0.2, [pad(ref, 2), v])
        plan.via("GND", *v, *GVIA)
    p25, i1 = u(25), pad("R502", 1)
    plan.track("/ethernet/PHY_ISET", "F.Cu", W_TP, [p25, (i1[0], p25[1])])
    plan.track("GND", "F.Cu", 0.2, [pad("R502", 2), V_R502])
    plan.via("GND", *V_R502, *GVIA)
    for v in EP_VIAS:
        plan.via("GND", *v, *GVIA)
    for ref, (v1, v2) in (("C502", V_C502), ("C504", V_C504)):
        plan.track("3V3", "F.Cu", 0.3, [pad(ref, 1), v1])
        plan.via("3V3", *v1, *VIA)
        plan.track("GND", "F.Cu", 0.3, [pad(ref, 2), v2])
        plan.via("GND", *v2, *GVIA)


def management(pad, plan):
    """RST from its via west at y 20.2 to pin 32, R513 east of the via; MDIO from its via to pin 23 and R512; MDC on
    B.Cu under the RX lines and up under pin 22; CRS and RXER south to R515 and R516."""
    w, c = W_TP, 0.2
    u = lambda n: pad("U7", n)
    p32 = u(32)
    plan.via("/ETH_PHY_RST_N", *RST_V, *VIA)
    plan.track("/ETH_PHY_RST_N", "F.Cu", w, [RST_V, (p32[0] + 0.4 + (p32[1] - Y_RST), Y_RST), (p32[0] + 0.4, p32[1]), p32])
    plan.track("/ETH_PHY_RST_N", "F.Cu", w, [RST_V, pad("R513", 1)])
    plan.track("GND", "F.Cu", 0.2, [pad("R513", 2), V_R513])
    plan.via("GND", *V_R513, *GVIA)
    p23, m2 = u(23), pad("R512", 2)
    plan.via("/ETH_MDIO", *MDIO_V, *GVIA)
    plan.track("/ETH_MDIO", "F.Cu", w, [p23, (p23[0], MDIO_V[1] - 0.4), (p23[0] + 0.4, MDIO_V[1]), MDIO_V, m2])
    plan.track("3V3", "F.Cu", 0.2, [pad("R512", 1), V_R512])
    plan.via("3V3", *V_R512, *VIA)
    # MDC: B.Cu from its first via (55.65, 24.1) east at y 24.5, up under pin 22
    yb = 24.5
    plan.track("/ETH_MDC", "B.Cu", w, [MDC_V1, (MDC_V1[0] + (yb - MDC_V1[1]), yb), (MDC_V2[0] - (MDC_V2[1] - yb), yb), MDC_V2])
    plan.via("/ETH_MDC", *MDC_V2, *GVIA)
    plan.track("/ETH_MDC", "F.Cu", w, [MDC_V2, u(22)])
    # CRS straight south to R515; RXER south, then south-east into R516
    plan.track("/ethernet/PHY_CRS", "F.Cu", w, [u(20), pad("R515", 2)])
    p21, x2 = u(21), pad("R516", 2)
    d = x2[0] - p21[0]           # the 45-degree step east, ending 0.15 mm above the pad's centre
    plan.track("/ethernet/PHY_RXER", "F.Cu", w, [p21, (p21[0], x2[1] - 0.15 - d), (x2[0], x2[1] - 0.15), x2])
    a, b = pad("R515", 1), pad("R516", 1)
    plan.track("3V3", "F.Cu", 0.2, [a, b])
    plan.track("3V3", "F.Cu", 0.2, [((a[0] + b[0]) / 2, a[1]), V_R515])
    plan.via("3V3", *V_R515, *VIA)


def build(pad):
    plan = route.Plan()
    pairs(pad, plan)
    tp_lines(pad, plan)
    hops(pad, plan)
    west(pad, plan)
    tuned_clock(pad, plan)
    crystal(pad, plan)
    supplies(pad, plan)
    management(pad, plan)
    return plan
