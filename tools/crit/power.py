"""Power group: the 5 V input path (VIN, VBUS -> U6 -> 5V_SYS), the 3.3 V buck U5 with L101, the V_ACC switch U9.

Data sheets (docs/reference/): tps2121.pdf section 12.1 p.33 (short wide traces, vias at the input and output pins),
tlv62569.pdf section 10.1 p.13 (caps and inductor close, cap grounds to power GND, FB away from SW), tps2553.pdf
section 9.4.1 p.25 (100 nF at IN/GND, output caps).

Since 2026-12-13 (bottom option A: J1 in the middle, P1 4.5 mm higher) the input path lies in the bottom right corner
that J1 left, south of the Ethernet pairs' runs (B.Cu, y 57.4 and 58.3) and of U5:
U6 (TPS2121) turned 180 at (59.8, 65.6): IN1 (VIN, pin 7) faces north-west, IN2 (VBUS, pin 2) north-east, the outputs
(pins 1, 8) south, joined under the chip. D102 (VIN TVS) and C102 stand at P1's b1. VIN runs from b1 (a plated hole)
on B.Cu to three vias west of U6 and into pin 7 on F.Cu; 5V_SYS leaves pin 8 west and runs north on F.Cu through
C104's pad (22 uF, the mux's output capacitor) to C108, U5's input capacitor: the two cross on different layers, the
5 V path to U5 has no via. VBUS comes from both of J1's VBUS pads on a B.Cu bar under P1's row b, up at x 43.6 east
of J1, along the bottom edge on F.Cu through D101 (VBUS TVS) and up the east side past C101 into pin 2.
The control pins: ST, ILM (R115), SS (C103) and GND south; PR1, OV1, OV2, CP2 north, in rows 0.3 mm apart to the
dividers east of U6 (R107/R108/R126, R111/R112, R113/R114, R125/R110/R109); their supply ends are left to the router.
D701's VBUS pin 5 (the USB-C ESD array) joins the VBUS bar by a via between its rows and a 0.2 mm B.Cu line down P1's
column between a7/a6 and b7/b6. A 0.5 mm B.Cu branch runs north from U5's input to U9.
U5 (TLV62569) turned -90: SW faces north into L101, VIN faces the feed, the GND pin runs under the body (one via
there) to C108's ground pad right below VIN: the input loop is C108 - VIN - GND - C108. FB is on the east side,
away from SW. L101's 3V3 end has four vias into the 3V3 plane.
V_ACC leaves U9 east, runs south on F.Cu at x 62.1 (over the Ethernet pairs' diagonal, which it crosses on the
other layer), drops at (62.45, 60.75), runs on B.Cu south to y 70.9, west along the bottom edge, between the front
and rear shell tabs of J1 at y 68.6, and up into b9: it crosses no USB pair.
"""
import sys

import route  # noqa: E402

GV = (0.4, 0.2)      # ground via
PV = (0.45, 0.2)     # power via

PLACE = {
    "U6": (59.8, 65.6, 180),
    "D102": (53.3, 65.9, -90),       # VIN pad 1 north, beside b1 (P1's pads stay out of its courtyard)
    "D101": (48.0, 67.8, 90),        # VBUS pad 1 south, on the run along the bottom edge
    "C101": (62.85, 68.2, 0),        # on the VBUS column east of U6
    "C102": (52.9, 61.45, 0),        # VIN, between P1's b1 and C108
    "C104": (58.5, 62.0, 0),         # on the 5V_SYS column from U6 to C108
    "R115": (59.55, 68.4, -90), "C103": (60.6, 68.6, -90),     # under ILM and SS
    # the mux's dividers east of U6, the control net's pad towards the pins' rows: PR1 and OV1 north, CP2 and OV2 south
    "R108": (63.0, 62.4, 90), "R107": (64.05, 62.4, -90), "R126": (65.1, 62.4, -90),
    "R112": (66.15, 62.4, 90), "R111": (67.2, 62.4, -90),
    "R110": (63.0, 65.5, -90), "R125": (64.05, 65.5, 90), "R109": (65.1, 65.5, 90),
    "R114": (66.15, 65.5, -90), "R113": (67.2, 65.5, 90),
    "U5": (57.55, 56.6, -90),
    "C108": (56.6, 59.85, 0),
    "C109": (55.19, 56.4, 90),
    "L101": (56.9, 51.7, 90),
    "C110": (60.5, 50.5, 90),
    "C111": (60.5, 53.0, 0),
    "R120": (60.5, 57.65, 0),
    "R119": (60.5, 56.52, 180),
    "C107": (60.5, 55.39, 180),
    "U9": (56.6, 47.0, 0),
    "C112": (53.83, 46.52, -90),
    "C113": (61.0, 46.8, -90),
    "C114": (59.32, 45.8, 90),
}
ZONES = []

VIN, VBUS, V5, VACC, V3 = "VIN", "VBUS", "5V_SYS", "V_ACC", "3V3"
SW, FB, EN = "/power/BUCK3V3_SW", "/power/BUCK3V3_FB", "5V_SYS"
ST = "/PWR_SRC_ST"


def build(pad):
    p = route.Plan()
    T = p.track

    def via(net, x, y, size=PV):
        p.via(net, x, y, *size)

    # ---------------------------------------------------------------- VIN: P1 b1 -> D102, C102; B.Cu to U6 pin 7
    b1, b2 = pad("P1", "b1"), pad("P1", "b2")
    T(VIN, "F.Cu", 1.6, [b2, b1])                                   # b1-b2 on both layers, narrower than the pads
    T(VIN, "B.Cu", 1.6, [b2, b1])                                   # (1.8 mm since 2026-12-12; 2.0 mm on 2.1 mm pads)
    d1, d2 = pad("D102", 1), pad("D102", 2)
    T(VIN, "F.Cu", 1.2, [b1, (d1[0], b1[1])])                      # into D102's pad 1
    c102, g = pad("C102", 1), pad("C102", 2)
    T(VIN, "F.Cu", 0.6, [(c102[0], b1[1]), c102])
    via("GND", g[0], g[1] - 0.9, GV)
    T("GND", "F.Cu", 0.4, [g, (g[0], g[1] - 0.9)])
    for y in (d2[1] - 0.5, d2[1] + 0.5):                            # D102 GND, two vias east of the pad
        via("GND", d2[0] + 1.35, y, GV)
        T("GND", "F.Cu", 0.5, [(d2[0], y), (d2[0] + 1.35, y)])
    # the input current on B.Cu from b1 (a plated hole) to three vias west of U6, then F.Cu into pin 7: 5V_SYS leaves
    # pin 8 west on F.Cu and runs north, so the two cross on different layers
    x7, y7 = pad("U6", 7)
    xv = x7 - 0.825
    vy = (y7 - 1.9, y7 - 1.3, y7 - 0.7)
    T(VIN, "B.Cu", 1.2, [b1, (xv - 0.35, b1[1]), (xv, vy[0])])
    T(VIN, "B.Cu", 1.0, [(xv, vy[0]), (xv, vy[-1])])
    for y in vy:
        via(VIN, xv, y)
    T(VIN, "F.Cu", 0.5, [(xv, vy[0]), (xv, y7 - 0.3), (xv + 0.3, y7)])
    T(VIN, "F.Cu", 0.4, [(xv + 0.3, y7), (x7, y7)])                 # neck of the pad's width into pin 7

    # ---------------------------------------------------------------- VBUS: J1 -> B.Cu bar -> D101 -> U6 pin 2
    j4, j9 = pad("J1", "A4"), pad("J1", "A9")                      # A4/B9 west of the pair, A9/B4 east of it
    yb = 64.7                                                       # the bar, 0.4 mm under row b's round pads
    for jp, xs_ in ((j4, (j4[0] - 0.35, j4[0] + 0.25)), (j9, (j9[0] + 0.1, j9[0] + 0.7))):
        T(VBUS, "F.Cu", 0.6, [jp, (jp[0], yb)])
        T(VBUS, "F.Cu", 0.45, [(xs_[0], yb), (xs_[1], yb)])
        for x in xs_:
            via(VBUS, x, yb)
    xe_bar = 43.6                                                   # up again east of J1's shell tab
    T(VBUS, "B.Cu", 0.8, [(j4[0] - 0.35, yb), (xe_bar, yb), (xe_bar, yb + 1.2)])   # down over all three vias
    for y in (yb, yb + 0.6, yb + 1.2):
        via(VBUS, xe_bar, y)
    yr = 70.5                                                       # run along the bottom edge
    x2, y2 = pad("U6", 2)
    xl = 62.0                                                       # up the east side
    T(VBUS, "F.Cu", 1.0, [(xe_bar, yb), (xe_bar, yr - 0.5), (xe_bar + 0.5, yr), (xl - 0.5, yr), (xl, yr - 0.5),
                          (xl, y2)])                                # past C101's pad 1 on the way up
    T(VBUS, "F.Cu", 0.6, [(xl, y2), (x2 + 0.6, y2)])
    T(VBUS, "F.Cu", 0.4, [(x2 + 0.6, y2), (x2, y2)])                # neck into pin 2
    dv, dg = pad("D101", 1), pad("D101", 2)
    T(VBUS, "F.Cu", 1.0, [(dv[0], yr), dv])
    for y in (dg[1] - 0.3, dg[1] + 0.3):
        via("GND", dg[0] + 1.35, y, GV)
        T("GND", "F.Cu", 0.5, [(dg[0], y), (dg[0] + 1.35, y)])
    g = pad("C101", 2)
    via("GND", g[0] + 0.85, g[1], GV)
    T("GND", "F.Cu", 0.4, [g, (g[0] + 0.85, g[1])])
    # D701 pin 5: enclosed by the pair, so a via between its rows, a B.Cu line west, down P1's column between a7/a6 and
    # b7/b6 and onto the bar
    v5 = pad("D701", 5)
    vy5 = pad("D701", 2)[1] + 0.99                                  # 0.13 mm under pin 2's pad, 0.29 mm over the RX pair (B.Cu)
    xcol = (pad("P1", "a7")[0] + pad("P1", "a6")[0]) / 2
    via(VBUS, v5[0], vy5, GV)
    T(VBUS, "F.Cu", 0.2, [v5, (v5[0], vy5)])
    T(VBUS, "B.Cu", 0.2, [(v5[0], vy5), (xcol + 1.0, vy5), (xcol, vy5 + 1.0), (xcol, yb - 0.4), (j4[0] - 0.35, yb)])

    # ---------------------------------------------------------------- 5V_SYS: U6 -> west column -> C104 -> C108
    x8, y8 = pad("U6", 8)
    x1, y1 = pad("U6", 1)
    T(V5, "F.Cu", 0.4, [(x8, y8), (x1, y1)])                        # the two output pins joined under the chip
    c4, g4 = pad("C104", 1), pad("C104", 2)
    xc = c4[0]                                                      # the column, through C104's pad 1
    c8 = pad("C108", 1)
    yw = c4[1] - 0.6
    T(V5, "F.Cu", 0.6, [(x8, y8), (xc, y8)])
    T(V5, "F.Cu", 0.7, [(xc, y8), (xc, yw), (c8[0] + 0.25, yw), (c8[0] + 0.25, c8[1] + 0.45)])
    via("GND", g4[0] + 0.9, g4[1], GV)
    T("GND", "F.Cu", 0.5, [g4, (g4[0] + 0.9, g4[1])])
    # south pins: ST to a via, ILM to R115, SS to C103, GND to a via; R115's and C103's ground pads to one via
    s9, s10, s11, g12 = pad("U6", 9), pad("U6", 10), pad("U6", 11), pad("U6", 12)
    T(ST, "F.Cu", 0.1, [s9, (s9[0], s9[1] + 0.5), (s9[0] - 0.3, s9[1] + 0.8)])
    via(ST, s9[0] - 0.3, s9[1] + 0.8, GV)
    r15, r15g = pad("R115", 1), pad("R115", 2)
    c3, c3g = pad("C103", 1), pad("C103", 2)
    T("/power/MUX_ILM", "F.Cu", 0.2, [s10, r15])
    T("/power/MUX_SS", "F.Cu", 0.2, [s11, (s11[0], s11[1] + 0.6), (c3[0], s11[1] + 0.6 + c3[0] - s11[0]), c3])
    T("GND", "F.Cu", 0.2, [g12, (g12[0], g12[1] + 0.3), (g12[0] + 0.5, g12[1] + 0.8)])
    via("GND", g12[0] + 0.5, g12[1] + 0.8, GV)
    yg = r15g[1] + 0.65
    T("GND", "F.Cu", 0.3, [r15g, (r15g[0], yg), (c3g[0], yg), c3g])
    via("GND", (r15g[0] + c3g[0]) / 2, yg, GV)
    # north pins to the dividers: rows 0.3 mm apart, the westmost pin turns highest
    rows = {"/power/MUX_PR1": (6, 63.25, "R108", ("R107", 2), ("R126", 2)),
            "/power/MUX_OV1": (5, 63.55, "R112", ("R111", 2)),
            "/power/MUX_OV2": (4, 63.85, "R114", ("R113", 2)),
            "/power/MUX_CP2": (3, None, "R110", ("R125", 2), ("R109", 2))}
    for net, (pin, yrow, first, *more) in rows.items():
        xp, yp = pad("U6", pin)
        f = pad(first, 1)
        if yrow is None:
            T(net, "F.Cu", 0.1, [(xp, yp), (f[0], yp), f])
        else:
            T(net, "F.Cu", 0.1, [(xp, yp), (xp, yrow), (f[0], yrow), f])
        T(net, "F.Cu", 0.1, [f] + [pad(*m) for m in more])
    for r, dx, dy in (("R108", 0.2, -0.85), ("R112", 0.2, -0.85), ("R110", 0.2, 0.8), ("R114", 0.2, 0.8)):
        q = pad(r, 2)
        T("GND", "F.Cu", 0.2, [q, (q[0], q[1] + dy - 0.2 * (1 if dy > 0 else -1)), (q[0] + dx, q[1] + dy)])
        via("GND", q[0] + dx, q[1] + dy, GV)
    # U5 input: C109, VIN pin, C108; two vias north of it for the B.Cu branch to U9 (the Ethernet pairs run on B.Cu
    # 1.2 mm south of them since 2026-12-13)
    for y in (55.2, 55.75):
        via(V5, 54.45, y)
    T(V5, "F.Cu", 0.6, [(54.45, 55.2), (54.45, 56.85), (54.6, 57.2)])
    xv5, yv5 = pad("U5", 4)
    T(V5, "F.Cu", 0.8, [(54.6, 57.2), (xv5, 57.2)])
    T(V5, "F.Cu", 0.6, [(xv5, 57.2), (xv5, yv5)])
    T(V5, "F.Cu", 0.8, [(55.2, 57.2), (c8[0], 58.2), c8])
    T(V5, "F.Cu", 0.6, [c8, (xv5, yv5 + 0.5)])                     # C108 straight into VIN: the short side of the input loop
    c9 = pad("C109", 1)
    T(V5, "F.Cu", 0.5, [c9, (c9[0], 57.2)])
    g9 = pad("C109", 2)
    via("GND", g9[0], 55.25, GV)
    T("GND", "F.Cu", 0.4, [g9, (g9[0], 55.25)])
    # GND pin 2 under the body to C108 pad 2, via under the body and two at C108
    xg, yg5 = pad("U5", 2)
    c8g = pad("C108", 2)
    T("GND", "F.Cu", 0.6, [(xg, yg5), (xg, c8g[1])])
    via("GND", xg, 56.3, GV)                                        # 0.2 mm clear of the RX pair's keep-free strip
    via("GND", 58.4, 59.3, GV)
    T("GND", "F.Cu", 0.5, [c8g, (58.4, 59.3)])
    # EN (5V_SYS) via, B.Cu to the U9 branch
    xe5, ye5 = pad("U5", 1)
    T(EN, "F.Cu", 0.3, [(xe5, ye5), (xe5, 54.45), (59.15, 54.45)])
    via(EN, 59.15, 54.45, GV)
    T(EN, "B.Cu", 0.3, [(59.15, 54.45), (54.45, 54.45)])
    # branch to U9 on B.Cu, 0.5 mm
    T(V5, "B.Cu", 0.5, [(54.45, 55.75), (54.45, 50.0), (55.6, 48.85), (55.6, 45.6), (55.2, 45.2), (54.3, 45.2)])
    for x in (54.3, 54.85):
        via(V5, x, 45.2)
    xi, yi = pad("U9", 1)
    c12 = pad("C112", 1)
    T(V5, "F.Cu", 0.6, [(54.3, 45.2), (54.85, 45.2), (xi, yi)])
    T(V5, "F.Cu", 0.4, [c12, (xi, yi)])
    T(V5, "F.Cu", 0.4, [(54.3, 45.2), c12])
    # U9 GND and C112 GND
    xg9, yg9 = pad("U9", 2)
    c12g = pad("C112", 2)
    T("GND", "F.Cu", 0.4, [c12g, (xg9, yg9)])
    via("GND", 54.47, yg9, GV)

    # ---------------------------------------------------------------- SW, 3V3, FB
    xs, ys = pad("U5", 3)
    l1, l2 = pad("L101", 1), pad("L101", 2)
    T(SW, "F.Cu", 0.8, [(xs, ys), (xs, l1[1])])
    T(SW, "F.Cu", 0.6, [(xs, ys), (xs, ys - 0.6)])
    vx = (56.3, 56.85, 57.4, 57.95)
    for x in vx:
        via(V3, x, 49.62)
    T(V3, "F.Cu", 0.7, [(vx[0], 49.62), (vx[-1], 49.62)])
    T(V3, "F.Cu", 0.8, [(57.1, 49.62), (57.1, l2[1])])
    c10, c10g = pad("C110", 1), pad("C110", 2)
    T(V3, "F.Cu", 0.8, [(58.2, l2[1]), (59.4, l2[1]), c10])
    via("GND", c10g[0], 48.55, GV)
    via("GND", c10g[0] + 0.5, 48.55, GV)
    T("GND", "F.Cu", 0.6, [c10g, (c10g[0], 48.55)])
    c11, c11g = pad("C111", 1), pad("C111", 2)
    T(V3, "F.Cu", 0.4, [c10, c11])
    via("GND", 61.4, 53.65, GV)
    T("GND", "F.Cu", 0.4, [c11g, (61.4, 53.65)])
    xf, yf = pad("U5", 5)
    r20, r20g = pad("R120", 1), pad("R120", 2)
    r19f, r19v = pad("R119", 2), pad("R119", 1)
    c7f, c7v = pad("C107", 2), pad("C107", 1)
    T(FB, "F.Cu", 0.15, [(xf, yf), (xf, r20[1]), r20, r19f, c7f])
    via("GND", r20g[0], 59.3, GV)                                   # south of the Ethernet pairs' runs (B.Cu, y 57.4 and 58.3)
    T("GND", "F.Cu", 0.3, [r20g, (r20g[0], 59.3)])
    T(V3, "F.Cu", 0.25, [c7v, r19v, (61.5, r19v[1] - 0.55)])
    via(V3, 61.5, r19v[1] - 0.55, GV)

    # ---------------------------------------------------------------- V_ACC: U9 -> C114, C113 -> east, south, B.Cu to b9
    xo, yo = pad("U9", 6)
    c13, c13g = pad("C113", 1), pad("C113", 2)
    c14, c14g = pad("C114", 1), pad("C114", 2)
    T(VACC, "F.Cu", 0.5, [(xo, yo), (62.1, yo), (62.1, 60.4), (62.45, 60.75)])
    T(VACC, "F.Cu", 0.4, [c14, (c14[0], yo)])
    via("GND", c14g[0], 44.6, GV)
    T("GND", "F.Cu", 0.4, [c14g, (c14g[0], 44.6)])
    via("GND", c13g[0], 48.55, GV)
    T("GND", "F.Cu", 0.6, [c13g, (c13g[0], 48.55)])
    for y in (60.75, 61.3):
        via(VACC, 62.45, y)
    T(VACC, "F.Cu", 0.5, [(62.45, 60.75), (62.45, 61.3)])
    b9 = pad("P1", "b9")
    # 0.6 mm since 2026-12-12 (0.8 before). Along the bottom edge under D101 and D102, and between J1's front and rear
    # shell tabs (y 67.47 and 69.7) under the receptacle
    T(VACC, "B.Cu", 0.6, [(62.45, 60.75), (62.45, 70.4), (61.95, 70.9), (44.6, 70.9), (42.3, 68.6), (b9[0], 68.6), b9])
    return p
