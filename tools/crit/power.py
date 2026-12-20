"""Group power: the 5 V input path (VIN, VBUS -> U6 -> 5V_SYS), the 3.3 V converter U13
with L101, the accessory switch U9 and V_ACC to P1's b9.

Data sheets (docs/reference/):
- tps62130.pdf p.15-16 (input capacitor between PVIN and PGND as close as possible; 0.1 uF from AVIN to AGND),
  p.28 section 11.1 (AGND and PGND straight to the exposed pad and the ground plane; VOS by its own line from the
  output capacitor; FB, SS/TR and AVIN parts close to the IC; loops of high di/dt small), p.29 Figure 11-1 (input
  capacitor beside PVIN with its ground pad at the PGND corner, output capacitor beside PGND, VOS and EN leave the
  corner by vias, thermal vias in the pad).
- tps2121.pdf p.33 section 11 (IN1, IN2, OUT wide; bypass capacitors close to the device), section 12 and Figure 12-1
  (short wide traces, vias in the IN and OUT pads).
- tps2553.pdf p.25-26 section 9.4 and Figure 9-7 (100 nF at IN and GND; R_ILIM straight at ILIM, as short as possible).

Currents (tools/check_power.py CASES, design-spec section 3): VIN and VBUS 1.75 A, 5V_SYS 0.96 A to U13 + 0.638 A to
U9 + 0.15 A to the buzzer, V_ACC 0.638 A, 3V3 out of L101 about 1.2 A (design-spec 3V3 peak 1.31 A).
IPC-2221 outer layer, 35 um, 10 K rise: 1.75 A needs 0.65 mm, 1.31 A 0.44 mm, 0.96 A 0.28 mm, 0.64 A 0.16 mm.

Layout (board mm, y down):
- U13 rot 270: SW pins 1-3 face north into L101 pad 1 (1.2 mm); C108 east of the chip, its GND pad beside PGND 15/16
  and its 5V pad beside EN 13, joined to PVIN 11/12 round the south-east corner (F.Cu, no via in the loop); VOS by a
  via in pin 14 and a B.Cu line to the 3V3 vias between L101 pad 2 and C110; C110/C111 east of L101 pad 2, their ground
  by a F.Cu spine to C108's ground pad; FB divider west of pin 5, C117 (SS) and C116 (AVIN) south.
- 5V_SYS: vias in U6's OUT pads (8, 1) into a 1.0 mm B.Cu trunk north along x 60.3 to y 44.0; there east to three
  vias under C108 pad 1 and west (0.8 mm) to two vias in C105 pad 1 at U9's input. C104 (22 uF) on pin 8 west of U6.
- VIN on F.Cu: b2 - b1 - D102 pad 1 - U6 pin 7 from the west. VBUS on F.Cu from D101 pad 1 along the bottom edge, up
  at x 62.0 and into U6 pin 2 from the east, C101 on that column.
- The mux dividers in two rows north of U6 (west: PR1 and OV1, east: OV2 and CP2); their VIN, VBUS and ST ends by
  B.Cu lines with vias; GND and 3V3 ends by vias.
- V_ACC: two vias north of U9 pin 6, B.Cu down x 58.3 to the P2 lane (y 56.50, 0.5 mm) west to x 25.0, south to b9.
"""
import math

import route

GV = (0.4, 0.2)      # ground via, slow signals
PV = (0.45, 0.2)     # supply via

PLACE = {
    "TP104": (65, 7.5, 0),           # on the 3V3 plane only
    # fixed by the floorplan (docs/research/plan.md)
    "U13": (66.5, 39.5, 270), "L101": (66.5, 34.8, 90), "U6": (59.8, 65.6, 180), "U9": (56.6, 47, 0),
    "D101": (46, 69.3, 0), "D102": (54.05, 66.4, 270), "C113": (24.6, 54.9, 0), "C114": (27.3, 65.72, 270),
    # U13's parts
    "C108": (69.8, 39.6, 90),        # input 22 uF: GND pad north at PGND 15/16, 5V pad south at EN 13
    "C109": (71.75, 39.6, 90),       # 100 nF beside C108, same two nodes
    "C110": (70.1, 34.55, 270),      # output 22 uF: 3V3 pad north beside L101 pad 2, GND pad south
    "C111": (71.85, 34.1, 270),
    "C116": (66.3, 42.75, 270),      # AVIN 100 nF under pin 10
    "C117": (65.15, 42.75, 270),     # SS 3.3 nF under pin 9
    "R120": (63.25, 38.75, 180),     # FB divider beside pin 5, away from SW
    "R119": (63.25, 39.88, 0),
    "TP102": (71.6, 43.4, 0),       # clear of the three 5V_SYS vias under C108
    # U9's parts
    "C105": (55.3, 42.6, 90), "C106": (57.0, 42.6, 90), "C112": (53.83, 46.52, 270),
    "R121": (59.35, 46.5, 90),       # ILIM resistor beside pin 5
    "R122": (55.3, 49.5, 0), "R123": (57.6, 49.5, 0),
    "TP103": (58.7, 43.4, 0), "TP101": (62.9, 44.2, 0),
    # the mux
    "C101": (63.6, 66.3, 0), "C102": (53.0, 60.9, 90), "C103": (60.7, 68.6, 270), "C104": (57.0, 67.65, 270),
    "R115": (59.55, 68.45, 270),
    "R126": (54.44, 61.75, 270), "R108": (55.58, 61.75, 90), "R107": (56.72, 61.75, 270),
    "R111": (57.86, 61.75, 270), "R112": (59.0, 61.75, 90),
    "R114": (61.6, 61.75, 90), "R113": (62.74, 61.75, 270), "R110": (63.88, 61.75, 90), "R125": (65.02, 61.75, 270),
    "R116": (54.44, 59.55, 270),
}
ZONES = []
# VOS (U13 pin 14) is joined to the output only by its own B.Cu line, at the vias beside C110: the 3V3 plane stays off
# the via in the pin (tps62130.pdf p.28, 11.1: "connect the VOS pin in the shortest way to VOUT at the output capacitor.
# To avoid noise coupling into the VOS line, this connection should be separated from the VOUT power line/plane")
VOS_VIA = (68.203, 39.75)
NO_POUR = [("In4.Cu", (VOS_VIA[0] - 0.4, VOS_VIA[1] - 0.4, VOS_VIA[0] + 0.4, VOS_VIA[1] + 0.4))]
VIA_IN_PAD = [("U13", "14"), ("U13", "17"), ("L101", "2"), ("U6", "8"), ("U6", "1"), ("U6", "7"), ("C105", "1"), ("U9", "2"),
              ("C101", "1"), ("C113", "1"), ("C113", "2"), ("TP101", "1")]

V5, V3, VIN, VBUS, VACC, G = "5V_SYS", "3V3", "VIN", "VBUS", "V_ACC", "GND"
SW, FB, SS = "/power/BUCK3V3_SW", "/power/BUCK3V3_FB", "/power/BUCK3V3_SS"


def build(pad):
    p = route.Plan()
    T = p.track

    def via(net, x, y, size=PV):
        p.via(net, x, y, *size)

    # ================================================================ U13, the 3.3 V converter
    sw = [pad("U13", n) for n in (1, 2, 3)]
    l1, l2 = pad("L101", 1), pad("L101", 2)
    xs = sw[1][0]                                              # 66.75, the middle SW pin
    T(SW, "F.Cu", 1.2, [(xs, sw[0][1] - 0.29), (xs, l1[1] + 0.2)])   # pins 1-3 to the coil, 1.6 mm
    # GND pins into the exposed pad (tps62130 p.28: AGND and PGND straight to the pad)
    ep = PLACE["U13"][:2]                                      # the exposed pad (pad("U13", 17) is one of its vias)
    for n in (6, 7, 8):
        x, y = pad("U13", n)
        T(G, "F.Cu", 0.25, [(x + 0.25, y), (ep[0] - 0.65, y)])
    x4, y4 = pad("U13", 4)
    T(G, "F.Cu", 0.25, [(x4, y4 + 0.25), (x4, ep[1] - 0.65)])
    for n in (15, 16):
        x, y = pad("U13", n)
        T(G, "F.Cu", 0.25, [(x - 0.2, y), (ep[0] + 0.65, y)])
    via(G, ep[0], ep[1], GV)                                   # a fifth thermal via in the pad's middle
    # input loop: C108 pad 2 to PGND 15/16 (north bridge), C108 pad 1 to EN 13 and PVIN 12/11/AVIN 10 (south bridge)
    c8v, c8g = pad("C108", 1), pad("C108", 2)
    p15, p16 = pad("U13", 15), pad("U13", 16)
    yg = (p15[1] + p16[1]) / 2 - 0.05                          # 38.95
    T(G, "F.Cu", 0.6, [(p16[0] + 0.05, yg), (c8g[0] - 0.2, yg)])
    yv = pad("U13", 12)[1] + 0.04                              # 41.0, over the ends of pins 10-12
    T(V5, "F.Cu", 0.6, [(pad("U13", 10)[0] + 0.2, yv), (c8v[0], yv)])
    x13, y13 = pad("U13", 13)
    T(V5, "F.Cu", 0.25, [(x13 + 0.29, y13), (x13 + 0.29, yv)])   # EN tied to the input (tps62130 p.13)
    T(V5, "F.Cu", 0.6, [(c8v[0], c8v[1]), (c8v[0], yv)])
    # C109 in parallel, east of C108
    c9v, c9g = pad("C109", 1), pad("C109", 2)
    T(V5, "F.Cu", 0.4, [(c8v[0] + 0.5, c8v[1] - 0.25), (c9v[0], c8v[1] - 0.25)])
    T(G, "F.Cu", 0.4, [(c8g[0] + 0.5, c8g[1] + 0.25), (c9g[0], c8g[1] + 0.25)])
    via(G, (c8g[0] + c9g[0]) / 2 + 0.1, c8g[1] + 0.1, GV)
    via(G, p16[0] + 0.79, yg, GV)                              # in the PGND bridge, beside the pins
    # 5V_SYS from the B.Cu trunk: three vias under C108 pad 1
    yvv = c8v[1] + 1.2                                         # 41.75
    T(V5, "F.Cu", 0.45, [(c8v[0] - 0.6, yvv), (c8v[0] + 0.6, yvv)])
    T(V5, "F.Cu", 1.0, [(c8v[0], yv), (c8v[0], yvv)])
    for dx in (-0.6, 0.0, 0.6):
        via(V5, c8v[0] + dx, yvv)
    # VOS: via in pin 14, B.Cu north to the output vias (tps62130 p.28: VOS from the output capacitor)
    x14, y14 = pad("U13", 14)
    xvos = x14 + 0.24                                          # 68.2, the pad's outer half
    via(V3, xvos, y14, GV)
    assert math.dist((xvos, y14), VOS_VIA) < 0.01, "power: the VOS via left its hole in the 3V3 plane (NO_POUR)"
    # output: L101 pad 2 east to C110 pad 1, four vias into the 3V3 plane
    c10, c10g = pad("C110", 1), pad("C110", 2)
    c11, c11g = pad("C111", 1), pad("C111", 2)
    T(V3, "F.Cu", 0.9, [(l2[0] + 1.5, l2[1]), (c10[0] - 0.5, c10[1])])
    vx = (l2[0] + 1.7 + c10[0] - 0.725) / 2                    # between the coil's and the capacitor's pads
    for y in (l2[1] - 0.26, l2[1] + 0.24):
        via(V3, vx, y)
    via(V3, l2[0] + 1.25, l2[1])                               # in L101 pad 2
    via(V3, c10[0], c10[1] - 0.85)                             # north of C110 pad 1
    T(V3, "F.Cu", 0.45, [(c10[0], c10[1]), (c10[0], c10[1] - 0.85)])
    T(V3, "B.Cu", 0.15, [(xvos, y14), (xvos, l2[1] + 0.8), (vx, l2[1] + 0.24)])
    T(V3, "F.Cu", 0.4, [(c10[0] + 0.5, c10[1]), (c11[0], c11[1])])
    T(G, "F.Cu", 0.3, [c11g, (c11g[0], c10g[1] - 0.5), (c11g[0] - 0.5, c10g[1]), (c10g[0] + 0.5, c10g[1])])
    # GND spine C110 pad 2 -> C108 pad 2, four vias
    T(G, "F.Cu", 1.0, [(c10g[0], c10g[1]), (c10g[0], c8g[1] - 1.05), (c8g[0], c8g[1] - 0.75), (c8g[0], c8g[1])])
    for x in (c10g[0] - 0.3, c10g[0] + 0.35):
        for y in (c10g[1] + 1.1, c10g[1] + 1.8):
            via(G, x, y, GV)
    # FB: pin 5 west to R120 pad 1, down to R119 pad 2; R120 GND and R119 3V3 by vias
    x5, y5 = pad("U13", 5)
    r20f, r20g = pad("R120", 1), pad("R120", 2)
    r19v, r19f = pad("R119", 1), pad("R119", 2)
    T(FB, "F.Cu", 0.15, [(x5, y5), r20f, r19f])
    via(G, r20g[0] - 0.69, r20g[1], GV)
    T(G, "F.Cu", 0.25, [r20g, (r20g[0] - 0.69, r20g[1])])
    via(V3, r19v[0] - 0.69, r19v[1], GV)
    T(V3, "F.Cu", 0.25, [r19v, (r19v[0] - 0.69, r19v[1])])
    # SS: pin 9 to C117 pad 1; AVIN: pin 10 / the 5V bridge to C116 pad 1; their GND pads to one via
    x9, y9 = pad("U13", 9)
    c17, c17g = pad("C117", 1), pad("C117", 2)
    c16, c16g = pad("C116", 1), pad("C116", 2)
    T(SS, "F.Cu", 0.15, [(x9, y9), (x9, y9 + 0.65), c17])
    T(V5, "F.Cu", 0.3, [c16, (c16[0], yv)])
    T(G, "F.Cu", 0.3, [c16g, c17g, (c17g[0] - 0.35, c17g[1] - 0.35), (c17g[0] - 0.7, c17g[1] - 0.35)])
    via(G, c17g[0] - 0.7, c17g[1] - 0.35, GV)
    # TP102 on the 3V3 plane
    t2 = pad("TP102", 1)
    via(V3, t2[0] + 1.0, t2[1], GV)
    T(V3, "F.Cu", 0.3, [t2, (t2[0] + 1.0, t2[1])])

    # ================================================================ 5V_SYS: U6's OUT pads -> B.Cu trunk -> U13, U9
    o8, o1 = pad("U6", 8), pad("U6", 1)
    T(V5, "F.Cu", 0.4, [o8, o1])                               # the two OUT pins joined under the chip
    vo = [(o8[0] - 0.275, o8[1]), (o8[0] + 0.275, o8[1]), (o1[0] - 0.275, o1[1]), (o1[0] + 0.275, o1[1])]
    for x, y in vo:                                            # tps2121 p.33 Figure 12-1: vias in the OUT pads
        via(V5, x, y)
    T(V5, "B.Cu", 0.6, [vo[0], vo[-1]])
    xt, yt = 60.3, 44.0                                        # the trunk and the T at its north end
    T(V5, "B.Cu", 1.0, [(xt, o8[1]), (xt, yt)])
    T(V5, "B.Cu", 1.0, [(xt, yt), (c8v[0] - (yt - yvv), yt), (c8v[0], yvv)])     # east to the vias under C108
    T(V5, "B.Cu", 0.45, [(c8v[0] - 0.6, yvv), (c8v[0] + 0.6, yvv)])
    tp1 = pad("TP101", 1)
    via(V5, *tp1)                                              # TP101 sits on the branch
    c5v, c5g = pad("C105", 1), pad("C105", 2)
    c6v, c6g = pad("C106", 1), pad("C106", 2)
    v9 = [(c5v[0] - 0.3, c5v[1] + 0.05), (c5v[0] + 0.3, c5v[1] + 0.05)]   # two vias in C105 pad 1
    for x, y in v9:
        via(V5, x, y)
    T(V5, "B.Cu", 0.8, [(xt, yt), (v9[0][0], yt), v9[0]])
    T(V5, "B.Cu", 0.45, v9)
    # C104 on pin 8, west of U6
    c4v, c4g = pad("C104", 1), pad("C104", 2)
    T(V5, "F.Cu", 0.5, [(o8[0] - 0.2, o8[1]), (o8[0] - 0.8, o8[1]), (c4v[0] + 0.6, c4v[1] - 0.05), c4v])
    T(G, "F.Cu", 0.5, [c4g, (c4g[0], c4g[1] + 1.05)])
    T(G, "F.Cu", 0.4, [(c4g[0] - 0.4, c4g[1] + 1.05), (c4g[0] + 0.4, c4g[1] + 1.05)])
    for dx in (-0.4, 0.4):
        via(G, c4g[0] + dx, c4g[1] + 1.05, GV)
    # U9's input: C105 pad 1 to pin 1, C112 at pins 1 and 2, C106 beside C105
    i1, g2 = pad("U9", 1), pad("U9", 2)
    c12v, c12g = pad("C112", 1), pad("C112", 2)
    T(V5, "F.Cu", 0.6, [c5v, (c5v[0], i1[1] - 0.45), (i1[0], i1[1])])
    T(V5, "F.Cu", 0.4, [c12v, i1])
    T(G, "F.Cu", 0.4, [c12g, (g2[0] + 0.14, g2[1])])
    via(G, g2[0] + 0.14, g2[1], GV)                            # in U9 pin 2
    T(V5, "F.Cu", 0.3, [(c5v[0] + 0.5, c6v[1] + 0.1), (c6v[0], c6v[1] + 0.1)])
    T(G, "F.Cu", 0.3, [c5g, (c6g[0] - 0.45, c5g[1]), c6g])
    T(G, "F.Cu", 0.4, [c5g, (c5g[0], c5g[1] - 0.9)])
    T(G, "F.Cu", 0.4, [(c5g[0] - 0.3, c5g[1] - 0.9), (c5g[0] + 0.3, c5g[1] - 0.9)])
    for dx in (-0.3, 0.3):
        via(G, c5g[0] + dx, c5g[1] - 0.9, GV)

    # ================================================================ VIN: P1 b2, b1 -> D102 -> C102, U6 pin 7
    b1, b2 = pad("P1", "b1"), pad("P1", "b2")
    T(VIN, "F.Cu", 1.2, [b2, b1])
    T(VIN, "B.Cu", 1.2, [b2, b1])
    d2v, d2g = pad("D102", 1), pad("D102", 2)
    T(VIN, "F.Cu", 1.2, [b1, (d2v[0] - 1.4, b1[1]), d2v])
    c2v, c2g = pad("C102", 1), pad("C102", 2)
    T(VIN, "F.Cu", 0.6, [(c2v[0], b1[1]), c2v])
    T(G, "F.Cu", 0.4, [c2g, (c2g[0], c2g[1] - 0.75)])
    via(G, c2g[0], c2g[1] - 0.75, GV)
    p7 = pad("U6", 7)
    yin = p7[1] - 0.35                                         # 64.9
    T(VIN, "F.Cu", 1.0, [(d2v[0] + 0.45, yin), (p7[0] - 0.825, yin)])
    T(VIN, "F.Cu", 0.4, [(p7[0] - 0.825, p7[1]), p7])          # neck of the pad's height into pin 7
    v7 = (p7[0] - 0.275, p7[1])                                # tps2121 p.33: a via under the input pin, and a
    via(VIN, *v7)                                              # second way in on B.Cu beside the 0.4 mm neck
    T(G, "F.Cu", 0.5, [d2g, (d2g[0], d2g[1] + 1.65)])
    T(G, "F.Cu", 0.4, [(d2g[0] - 0.45, d2g[1] + 1.65), (d2g[0] + 0.45, d2g[1] + 1.65)])
    for dx in (-0.45, 0.45):
        via(G, d2g[0] + dx, d2g[1] + 1.65, GV)

    # ================================================================ VBUS: D101 pad 1 -> bottom edge -> U6 pin 2
    d1v, d1g = pad("D101", 1), pad("D101", 2)
    p2 = pad("U6", 2)
    xb, yb = 62.0, 71.05                                       # the column east of U6, the run along the bottom edge
    T(VBUS, "F.Cu", 1.0, [(d1v[0] + 0.6, d1v[1] + 0.5), (d1v[0] + 1.85, yb), (xb - 0.5, yb), (xb, yb - 0.5),
                          (xb, p2[1])])
    # the neck between the column and the pad (0.5 mm of it outside both) at twice the pad's width: at 0.4 mm it would
    # run at 98 A/mm2 (check_power); the round end stops 0.05 mm before the pad, where
    # the pad-wide track goes on in a piece of its own (a wide end in the middle of a track counts as dangling)
    neck = (p2[0] + 0.975, p2[1])
    T(VBUS, "F.Cu", 0.8, [(xb, p2[1]), neck])
    T(VBUS, "F.Cu", 0.4, [(xb, p2[1]), neck])
    T(VBUS, "F.Cu", 0.4, [neck, p2])
    c1v, c1g = pad("C101", 1), pad("C101", 2)
    T(VBUS, "F.Cu", 0.6, [(xb, c1v[1]), c1v])
    T(G, "F.Cu", 0.4, [c1g, (c1g[0] + 0.78, c1g[1])])
    via(G, c1g[0] + 0.78, c1g[1], GV)
    T(G, "F.Cu", 0.6, [d1g, (d1g[0] + 1.75, d1g[1])])
    T(G, "F.Cu", 0.4, [(d1g[0] + 1.75, d1g[1] - 0.35), (d1g[0] + 1.75, d1g[1] + 0.35)])
    for dy in (-0.35, 0.35):
        via(G, d1g[0] + 1.75, d1g[1] + dy, GV)

    # ================================================================ the mux's south pins: ST, ILM, SS, GND
    p9, p10, p11, p12 = (pad("U6", n) for n in (9, 10, 11, 12))
    ST = "/PWR_SRC_ST"
    sv = (p9[0] - 0.6, p9[1] + 1.0)                            # ST via south-west of pin 9 (58.45, 67.75)
    T(ST, "F.Cu", 0.15, [p9, (p9[0], p9[1] + 0.6), (p9[0] - 0.4, sv[1]), sv])
    via(ST, *sv, GV)
    r15, r15g = pad("R115", 1), pad("R115", 2)
    c3, c3g = pad("C103", 1), pad("C103", 2)
    T("/power/MUX_ILM", "F.Cu", 0.2, [p10, r15])
    T("/power/MUX_SS", "F.Cu", 0.15, [p11, (p11[0], p11[1] + 0.4), (c3[0], p11[1] + 0.4 + c3[0] - p11[0]), c3])
    gv12 = (p12[0] + 0.55, p12[1] + 0.7)
    T(G, "F.Cu", 0.2, [p12, (p12[0], p12[1] + 0.35), (p12[0] + 0.35, gv12[1]), gv12])
    via(G, *gv12, GV)
    gv15 = ((r15g[0] + c3g[0]) / 2, c3g[1] + 0.67)
    T(G, "F.Cu", 0.3, [r15g, gv15])
    T(G, "F.Cu", 0.3, [c3g, gv15])
    via(G, *gv15, GV)

    # ================================================================ the mux's dividers, two rows north of U6
    def S(ref, n):                                             # the control (south) pad of a row resistor
        return pad(ref, n)
    nets = {"PR1": "/power/MUX_PR1", "OV1": "/power/MUX_OV1", "OV2": "/power/MUX_OV2", "CP2": "/power/MUX_CP2"}
    rows = (("PR1", 6, 63.75, [("R107", 2), ("R108", 1), ("R126", 2)]),
            ("OV1", 5, 63.35, [("R112", 1), ("R111", 2)]),
            ("OV2", 4, 63.35, [("R114", 1), ("R113", 2)]),
            ("CP2", 3, 63.75, [("R110", 1), ("R125", 2)]))
    for name, pin, yrow, members in rows:
        xp, yp = pad("U6", pin)
        first = S(*members[0])
        T(nets[name], "F.Cu", 0.15, [(xp, yp), (xp, yrow), (first[0], yrow), first])
        T(nets[name], "F.Cu", 0.15, [S(*m) for m in members])
    yv_row = 60.6                                              # vias north of the rows
    for ref, n, net in (("R108", 2, G), ("R112", 2, G), ("R114", 2, G), ("R110", 2, G), ("R125", 1, V3),
                        ("R113", 1, VBUS)):
        q = pad(ref, n)
        T(net, "F.Cu", 0.2, [q, (q[0], yv_row)])
        via(net, q[0], yv_row, GV)
    # VIN to R107 and R111: their north pads joined, a via, B.Cu down to a via in the VIN track
    r7n, r11n = pad("R107", 1), pad("R111", 1)
    xvin = (r7n[0] + r11n[0]) / 2
    T(VIN, "F.Cu", 0.2, [r7n, r11n])
    T(VIN, "F.Cu", 0.2, [(xvin, r7n[1]), (xvin, yv_row)])
    via(VIN, xvin, yv_row, GV)
    via(VIN, xvin, yin)
    T(VIN, "B.Cu", 0.2, [(xvin, yv_row), (xvin, yin)])
    T(VIN, "B.Cu", 0.5, [v7, (xvin, yin)])
    # VBUS to R113: B.Cu from its via down to a via in C101 pad 1
    r13n = pad("R113", 1)
    via(VBUS, r13n[0], c1v[1], GV)
    T(VBUS, "B.Cu", 0.2, [(r13n[0], yv_row), (r13n[0], c1v[1])])
    # ST: R126's north pad and R116's south pad, a via between them, B.Cu to the ST via at pin 9
    r26n, r16s, r16n = pad("R126", 1), pad("R116", 2), pad("R116", 1)
    st2 = (r26n[0], (r26n[1] + r16s[1]) / 2)
    T(ST, "F.Cu", 0.15, [r16s, r26n])
    via(ST, *st2, GV)
    T(ST, "B.Cu", 0.15, [st2, (st2[0], sv[1]), sv])
    T(V3, "F.Cu", 0.2, [r16n, (r16n[0], r16n[1] - 0.69)])
    via(V3, r16n[0], r16n[1] - 0.69, GV)

    # ================================================================ U9: ILIM, EN, FAULT, V_ACC
    i3, i4, i5, i6 = (pad("U9", n) for n in (3, 4, 5, 6))
    r21, r21g = pad("R121", 1), pad("R121", 2)
    T("/power/ACC_ILIM", "F.Cu", 0.15, [i5, r21])                # tps2553 p.25: R_ILIM straight at the pin
    gv21 = (r21g[0] - 0.4, r21g[1] - 0.74)                     # (58.95, 45.25), west of contract E1's strip
    T(G, "F.Cu", 0.25, [r21g, (gv21[0], r21g[1] - 0.4), gv21])
    via(G, *gv21, GV)
    r22, r22g = pad("R122", 1), pad("R122", 2)
    r23v, r23 = pad("R123", 1), pad("R123", 2)
    T("/ACC_PWR_EN", "F.Cu", 0.2, [(i3[0] - 0.46, i3[1]), (r22[0], i3[1] + 0.21), r22])
    T("/ACC_PWR_FLT_N", "F.Cu", 0.2, [(i4[0] + 0.16, i4[1]), (r23[0], i4[1] + 0.21), r23])
    T(G, "F.Cu", 0.25, [r22g, (r22g[0], r22g[1] + 0.8)])
    via(G, r22g[0], r22g[1] + 0.8, GV)
    gv23 = (r23v[0] - 0.54, r23v[1] + 0.8)
    T(V3, "F.Cu", 0.2, [r23v, (r23v[0], r23v[1] + 0.26), gv23])
    via(V3, *gv23, GV)
    # V_ACC: pin 6 north to two vias, TP103, B.Cu down x 58.3 into the P2 lane (y 56.50, 0.5 mm) to b9
    xa, ya = 58.3, 45.0
    va = [(i6[0] + 0.013, ya), (xa, ya)]
    T(VACC, "F.Cu", 0.5, [i6, va[0]])
    T(VACC, "F.Cu", 0.45, va)
    for x, y in va:
        via(VACC, x, y)
    t3 = pad("TP103", 1)
    T(VACC, "F.Cu", 0.3, [va[0], (t3[0], ya - (t3[0] - va[0][0])), t3])
    b9 = pad("P1", "b9")
    T(VACC, "B.Cu", 0.5, va)
    T(VACC, "B.Cu", 0.5, [(xa, ya), (xa, 56.5), (25.0, 56.5), (25.0, 61.5), b9])
    c13, c13g = pad("C113", 1), pad("C113", 2)
    v13 = (c13[0], c13[1] + 0.35)
    via(VACC, *v13)                                            # in C113 pad 1
    T(VACC, "B.Cu", 0.5, route.walk([(25.0, 56.5), v13], diag_first=True))
    via(G, c13g[0], c13g[1] + 0.35, GV)                        # in C113 pad 2
    c14, c14g = pad("C114", 1), pad("C114", 2)
    T(VACC, "F.Cu", 0.4, [c14, (c14[0], b9[1] + 0.8), b9])
    T(G, "F.Cu", 0.3, [c14g, (c14g[0] - 0.75, c14g[1])])
    via(G, c14g[0] - 0.75, c14g[1], GV)
    return p
