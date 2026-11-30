"""Power group: the 5 V input path (VIN, VBUS -> U6 -> 5V_SYS), the 3.3 V buck U5 with L101, the V_ACC switch U9.

Data sheets (docs/reference/): tps2121.pdf section 12.1 p.33 (short wide traces, vias at the input and output pins),
tlv62569.pdf section 10.1 p.13 (caps and inductor close, cap grounds to power GND, FB away from SW), tps2553.pdf
section 9.4.1 p.25 (100 nF at IN/GND, output caps).

U6 (TPS2121) turned 180: IN1 (VIN, pin 7) faces north-west and IN2 (VBUS, pin 2) north-east, so VIN comes up the
west side from P1 and VBUS up the east side from J1 without crossing; the outputs (pins 1, 8) leave east and west
into two 0.5 mm columns that drop through four vias to a B.Cu bar under the chip (north of the Ethernet pairs).
5V_SYS crosses the USB-C pair once, on B.Cu at y 56.2 (right angle, vias 0.5 mm clear), to U5's input; a 0.5 mm
B.Cu branch runs north from there to U9.
U5 (TLV62569) turned -90: SW faces north into L101, VIN faces the feed, the GND pin runs under the body (one via
there) to C108's ground pad right below VIN: the input loop is C108 - VIN - GND - C108. FB is on the east side,
away from SW. L101's 3V3 end has four vias into the In2 plane.
D102 (VIN TVS) stands right at P1's VIN pads, D101 (VBUS TVS) east of J1.
V_ACC leaves U9 east, runs south on F.Cu at x 62.1 (beside J3, over the Ethernet pairs' diagonal, which it crosses
on the other layer), drops at (62.45, 60.75) and runs on B.Cu along y 68.9 south of P1's row b to b9: it crosses
no USB pair.
"""
import sys

import route  # noqa: E402

GV = (0.4, 0.2)      # ground via
PV = (0.45, 0.2)     # power via

PLACE = {
    "U6": (48.7, 56.4, 180),
    "D102": (47.95, 70.05, 180),
    "D101": (64.4, 62.0, 90),
    "C101": (51.1, 54.8, 90),
    "C102": (45.1, 55.0, 90),
    "C104": (44.875, 58.45, -90),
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


def build(pad):
    p = route.Plan()
    T = p.track

    def via(net, x, y, size=PV):
        p.via(net, x, y, *size)

    # ---------------------------------------------------------------- VIN: P1 b1/b2 -> D102, channels -> U6 pin 7
    b1, b2 = pad("P1", "b1"), pad("P1", "b2")
    T(VIN, "F.Cu", 2.0, [b2, b1])                                   # b1-b2 on both layers
    T(VIN, "B.Cu", 2.0, [b2, b1])
    d1 = pad("D102", 1)
    T(VIN, "F.Cu", 1.0, [(50.0, b1[1]), (50.0, d1[1])])           # b1 -> D102 VIN pad below
    d2 = pad("D102", 2)
    b3 = pad("P1", "b3")
    T("GND", "F.Cu", 0.8, [b3, (45.4, 69.4), (d2[0], d2[1])])      # D102 GND -> b3 (through-hole GND) and vias
    for x in (44.0, 44.6):
        via("GND", x, 70.75, GV)
    T("GND", "F.Cu", 0.6, [(44.0, 70.75), (d2[0], 70.75)])
    # channels between row a's pads: x 49.0 (a1/a2) and x 46.0 (a2/a3), 0.7 mm
    T(VIN, "F.Cu", 0.7, [(49.0, b1[1]), (49.0, 62.9)])
    T(VIN, "F.Cu", 0.7, [b2, (46.0, b2[1]), (46.0, 62.9)])
    T(VIN, "F.Cu", 0.9, [(49.0, 62.9), (46.4, 62.9)])              # strip north of row a
    T(VIN, "F.Cu", 0.8, [(46.4, 63.0), (46.4, 55.4)])              # column west of U6, x 46.0..46.8
    x7, y7 = pad("U6", 7)
    T(VIN, "F.Cu", 0.5, [(46.4, 55.65), (47.35, 55.65), (47.35, y7)])  # widens the way into pin 7; ends on the neck
    T(VIN, "F.Cu", 0.4, [(46.4, y7), (x7, y7)])                    # neck of the pad's width into pin 7
    c102 = pad("C102", 1)
    T(VIN, "F.Cu", 0.6, [c102, (46.4, c102[1])])
    g = pad("C102", 2)
    via("GND", g[0] - 0.8, g[1], GV)
    T("GND", "F.Cu", 0.4, [g, (g[0] - 0.8, g[1])])

    # ---------------------------------------------------------------- VBUS: J1 -> U6 pin 2, D101, D701 pin 5
    a4, a9 = pad("J1", "A4"), pad("J1", "A9")
    x2, y2 = pad("U6", 2)
    T(VBUS, "F.Cu", 0.4, [(x2, y2), (50.2, y2)])                   # pin 2 east end
    T(VBUS, "F.Cu", 0.6, [(49.95, 55.6), (50.6, 55.6)])            # block north of the 5V_SYS column
    T(VBUS, "F.Cu", 1.0, [(51.1, 55.2), (51.1, 62.85), (54.7, 62.85)])
    T(VBUS, "F.Cu", 1.0, [(54.7, 62.85), (54.7, 64.6)])           # B8 (SBU2, no connect) at x 55.1..55.4 below
    T(VBUS, "F.Cu", 0.6, [(a4[0], 64.6), a4])
    c101 = pad("C101", 1)
    T(VBUS, "F.Cu", 0.8, [c101, (51.1, 56.0)])
    g = pad("C101", 2)
    via("GND", 52.05, g[1], GV)
    T("GND", "F.Cu", 0.4, [g, (52.05, g[1])])
    # A4/B9 group to A9/B4 group: B.Cu under the USB-C pair, south of the Ethernet pairs
    for x in (54.9, 55.45, 58.55, 59.05):
        via(VBUS, x, 64.3)
    T(VBUS, "F.Cu", 0.5, [(54.9, 64.3), (55.45, 64.3)])
    T(VBUS, "B.Cu", 0.8, [(54.9, 64.3), (59.05, 64.3)])
    dv = pad("D101", 1)
    T(VBUS, "F.Cu", 0.8, [(58.55, 64.3), (dv[0], 64.3)])
    T(VBUS, "F.Cu", 0.6, [(a9[0], 64.3), a9])
    dg = pad("D101", 2)
    for y in (dg[1] - 0.55, dg[1]):
        via("GND", 65.75, y, GV)
        T("GND", "F.Cu", 0.5, [(dg[0], y), (65.75, y)])
    # D701 pin 5: enclosed by the pair, so a via between its rows (north of the Ethernet strips) and a B.Cu branch
    v5 = pad("D701", 5)
    via(VBUS, v5[0], 59.43, GV)
    T(VBUS, "F.Cu", 0.2, [v5, (v5[0], 59.43)])
    T(VBUS, "B.Cu", 0.2, [(v5[0], 59.43), (51.2, 59.43)])
    via(VBUS, 51.2, 59.43, GV)

    # ---------------------------------------------------------------- 5V_SYS: U6 -> B.Cu bar -> U5, U9
    x8, y8 = pad("U6", 8)
    x1, y1 = pad("U6", 1)
    xw, xe = 47.155, 50.245
    T(V5, "F.Cu", 0.4, [(x8, y8), (xw, y8)])
    T(V5, "F.Cu", 0.51, [(xw, y8 - 0.1), (xw, 58.1)])
    T(V5, "F.Cu", 0.4, [(x1, y1), (xe, y1)])
    T(V5, "F.Cu", 0.51, [(xe, y1 - 0.1), (xe, 58.1)])
    for x in (xw, xe):
        for y in (57.55, 58.1):
            via(V5, x, y)
    T(V5, "B.Cu", 1.05, [(xw, 57.825), (xe, 57.825), (51.1, 56.97), (51.1, 56.2), (54.45, 56.2)])
    # U6 pin 12 (GND) via
    g12 = pad("U6", 12)
    T("GND", "F.Cu", 0.2, [g12, (g12[0], 58.65)])
    via("GND", g12[0], 58.65, GV)
    # C104 (22 uF) west of the VIN column, on the bar through B.Cu
    c4, g4 = pad("C104", 1), pad("C104", 2)
    via(V5, 43.9, c4[1])
    T(V5, "F.Cu", 0.6, [c4, (43.9, c4[1])])
    T(V5, "B.Cu", 0.8, [(43.9, c4[1]), (45.0, 57.825), (xw, 57.825)])
    via("GND", 43.9, g4[1], GV)
    T("GND", "F.Cu", 0.6, [g4, (43.9, g4[1])])
    # U5 input: three vias east of the pair, C109, VIN pin, C108
    for y in (55.75, 56.3, 56.85):
        via(V5, 54.45, y)
    T(V5, "F.Cu", 0.6, [(54.45, 55.75), (54.45, 56.85), (54.6, 57.2)])
    xv, yv = pad("U5", 4)
    T(V5, "F.Cu", 0.8, [(54.6, 57.2), (xv, 57.2)])
    T(V5, "F.Cu", 0.6, [(xv, 57.2), (xv, yv)])
    c8 = pad("C108", 1)
    T(V5, "F.Cu", 0.8, [(55.2, 57.2), (c8[0], 58.2), c8])
    T(V5, "F.Cu", 0.6, [c8, (xv, yv + 0.5)])                       # C108 straight into VIN: the short side of the input loop
    c9 = pad("C109", 1)
    T(V5, "F.Cu", 0.5, [c9, (c9[0], 57.2)])
    g9 = pad("C109", 2)
    via("GND", g9[0], 55.25, GV)
    T("GND", "F.Cu", 0.4, [g9, (g9[0], 55.25)])
    # GND pin 2 under the body to C108 pad 2, via under the body and two at C108
    xg, yg = pad("U5", 2)
    c8g = pad("C108", 2)
    T("GND", "F.Cu", 0.6, [(xg, yg), (xg, c8g[1])])
    via("GND", xg, 56.6, GV)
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
    via("GND", 61.5, 57.15, GV)
    T("GND", "F.Cu", 0.3, [r20g, (61.5, 57.15)])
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
    T(VACC, "B.Cu", 0.8, [(62.45, 60.75), (62.45, 68.9), (b9[0], 68.9), b9])
    return p
