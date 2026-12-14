"""Group lcd: the panel's supply and control lines at J2 (Startek KD040WXFID017, since 2026-12-12), drawn before the
autorouter runs because it left them open in the first routing of the new board (2026-12-12: LCD_RST_N, both 3V3
pins of U12 and J2's VCI pin).

J2's pads 11 to 20 take their tracks from the north (critical.dsi), into the area the DSI lanes close off on F.Cu:
the clock on the west and north, D1 and D0 on the east. The panel's I/O supply U11 (TLV75518P, 1.8 V), its reset
level shifter U12 (SN74LVC1T45, A side 3V3, B side LCD_IOVCC) and their capacitors stand in there, under the tail's
second run (low packages: WSON-6 0.8 mm, SOT-563 0.6 mm; docs/reference/tlv755p.pdf p.48, sn74lvc1t45.pdf p.28).
Pin numbers: tlv755p.pdf p.3 (DRV: 1 OUT, 3 GND, 4 EN, 6 IN, pad GND), sn74lvc1t45.pdf p.2 (DRL: 1 VCCA, 2 GND, 3 A,
4 B, 5 DIR, 6 VCCB); J2 pad n is the panel's pin 21 - n (tools/sheets/display.py).

All on F.Cu inside the area, 0.1 mm signals, 0.15 mm LCD_IOVCC, 0.2 mm 3V3:
  - LCD_RESX: U12.4 straight south to J2.12.
  - LCD_IOVCC: U12.6, C409, C407 and U11.1 in a ring north of the parts; from U11.1 south through the 0.52 mm gap
    between U12 and U11 to J2.14.
  - 3V3: U12.1 north to C408.1; U12.5 (DIR, high: A to B) under U12's body west to a via between U12 and the clock.
    J2.15 north to a via of its own; U11.6 and C406 share one. U11's other pins and C402 get their vias from
    tools/pcb.py plan_fanout.
  - LCD_TE, LED_K, LED_A: J2.13, J2.19 and J2.17 north to a via each, on B.Cu west under the clock in three lanes
    (y 45.0, 45.6, 46.2), up again west of it, between the clock's meander and USBC_CC2_SENSE's B.Cu diagonal, and on
    F.Cu: LCD_TE to the test pad TP401, LED_K west and north between C404 and C401 into R409.1 (the current sense
    resistor; TPS61169 FB is on the same node), LED_A west onto the long group's LED_A track C404 - D401 (x 26.05).
    The lanes keep the order of their ends on both sides, so nothing crosses.
  - LED_K to the boost converter's FB pin U8.3 (TPS61169): the long group's LED_A track (TP402, C404, D401, R410) walls
    U8 off on F.Cu and ACC_IO1_PAD on B.Cu, except where ACC_IO1_PAD hops onto F.Cu at x 27.65: U8.3 to a via south
    of it, on B.Cu east through that gap (0.15 mm each side) to a via on LED_K's track at x 28.4, 5.8 mm before R409.1
    (the autorouter left this one open on 2026-12-12). FB carries no current; the LED current's drop in those 5.8 mm
    of 0.15 mm track adds about 0.8 mV to the 204 mV FB reads (0.4 %).
B.Cu lines of the long group cross the area on diagonals (ACC_PWR_EN, PWR_SRC_ST, ACC_PWR_FLT_N, USBC_CC2_SENSE):
the vias keep 0.2 mm or more from them, and 0.3 mm or more from the DSI tracks. PWR_SRC_ST was moved beside
ACC_PWR_EN for this (tools/crit/long.py, 2026-12-12).

LCD_RST_N from the P4 (R404, U1 pin 3) is the Newhaven board's route of the long group (as committed on 2026-12-03),
with a new end: its last B.Cu diagonal (x - y = -6.85, between ACC_INT_N_PAD and PWR_SRC_ST) is drawn on under the
clock's meander to a via west of U12, and a short F.Cu track goes into U12.3.
"""
import math

import route

PLACE = {
    # U12's VCCB and U11's OUT face each other; the placer found no room near J2 for any of them (crit-track keepouts).
    "U12": (37.2, 41.5, 0),
    "U11": (39.85, 41.5, 0),
    "C409": (37.85, 39.5, 90), "C407": (38.95, 39.25, 90), "C408": (36.6, 39.5, 90), "C406": (41.75, 42.3, 270),
    "C402": (39.85, 43.4, 0),
    "C401": (29.3, 41.3, 90), "TP401": (30.6, 43.9, 0),     # west of the tail (C401 is an 0603, too high under it)
}
ZONES = []
SIG, SUP = (0.4, 0.2), (0.45, 0.2)      # signal via, 3V3 via: diameter, drill

# LCD_RST_N from R404 (P4 side) to the via west of U12: tracks (layer, points) and vias.
RST_TRACKS = [
    ("B.Cu", [(35.7, 42.25), (35.4, 42.25), (22.05, 28.9), (22.05, 28.55)]),
    ("F.Cu", [(22.05, 28.55), (22.05, 28.25), (21.35, 27.55), (20.6, 27.55), (19.85, 26.8), (19.85, 26.1), (19.9, 26.05),
              (19.9, 24.9), (19.25, 24.25)]),
    ("B.Cu", [(19.25, 24.25), (19.25, 23.85), (21.25, 21.85), (21.3, 21.85), (21.5, 21.65), (21.55, 21.65)]),
    ("F.Cu", [(21.55, 21.65), (21.6, 21.65), (23.7, 19.55), (23.7, 18.85)]),
    ("B.Cu", [(23.7, 18.85), (24.1, 18.45), (33.35, 18.45), (34.25, 17.55), (34.25, 17.35), (34.35, 17.25), (34.6, 17.25),
              (34.7, 17.15), (36.5, 17.15), (36.85, 17.5)]),
    ("F.Cu", [(36.85, 17.5), (36.85, 17.45)]),      # joins the p4 group's track U1.3 - R404.2 (tools/crit/p4.py w3_0)
]
RST_VIAS = [(35.7, 42.25), (22.05, 28.55), (19.25, 24.25), (21.55, 21.65), (23.7, 18.85), (36.85, 17.5)]

# pads the drawing is made for (tools/pcb.py FIXED and PLACE above): checked, so that a moved part stops the run
ENDS = {("U12", "1"): (36.487, 41.0), ("U12", "3"): (36.487, 42.0), ("U12", "4"): (37.913, 42.0),
        ("U12", "5"): (37.913, 41.5), ("U12", "6"): (37.913, 41.0), ("U11", "1"): (38.962, 40.85),
        ("C408", "1"): (36.6, 39.98), ("C409", "1"): (37.85, 39.98), ("C407", "1"): (38.95, 39.73),
        ("J2", "12"): (37.75, 50.03), ("TP401", "1"): (30.6, 43.9), ("R404", "2"): (36.41, 17.65),
        ("R409", "1"): (29.025, 38.7), ("U8", "3"): (23.1625, 45.15)}


def build(pad):
    off = [k for k, xy in ENDS.items() if math.dist(pad(*k), xy) > 2e-3]
    assert not off, f"lcd: pads moved under the routes: {off}"
    p = route.Plan()
    jx = {n: pad("J2", n)[0] for n in (12, 13, 14, 15, 17, 19)}
    jy = pad("J2", 12)[1]

    for layer, pts in RST_TRACKS:
        p.track("/LCD_RST_N", layer, 0.1, pts)
    for x, y in RST_VIAS:
        p.via("/LCD_RST_N", x, y, *SIG)
    a3 = pad("U12", 3)
    p.track("/LCD_RST_N", "F.Cu", 0.1, [(35.7, 42.25), (35.95, 42.0), a3])

    b4 = pad("U12", 4)
    p.track("/display/LCD_RESX", "F.Cu", 0.1, [b4, (b4[0], 42.25), (jx[12], 42.25 + b4[0] - jx[12]), (jx[12], jy)])

    io = "/display/LCD_IOVCC"
    c409, c407, u11 = pad("C409", 1), pad("C407", 1), pad("U11", 1)
    gap = (pad("U12", 6)[0] + 0.34 + u11[0] - 0.1875) / 2      # middle of the gap between U12's and U11's pad rows
    p.track(io, "F.Cu", 0.15, [(37.88, c409[1]), (37.88, pad("U12", 6)[1])])
    p.track(io, "F.Cu", 0.15, [(c409[0], 39.85), (c407[0], 39.85)])
    p.track(io, "F.Cu", 0.15, [c407, (c407[0], u11[1])])
    p.track(io, "F.Cu", 0.15, [u11, (gap, u11[1]), (gap, 42.76), (jx[14], 42.76 + jx[14] - gap), (jx[14], jy)])

    c408, v33 = pad("C408", 1), (35.9, 40.6)
    p.track("3V3", "F.Cu", 0.2, [(c408[0], pad("U12", 1)[1]), c408])
    p.track("3V3", "F.Cu", 0.15, [pad("U12", 5), (37.2, pad("U12", 5)[1]), (37.2, 40.6), v33])
    p.via("3V3", *v33, *SUP)
    p.track("3V3", "F.Cu", 0.2, [(jx[15], jy), (jx[15], 48.85)])
    p.via("3V3", jx[15], 48.85, *SUP)
    # U11's input pin 6 and its capacitor C406 on one via (since 2026-12-13: D1's meander on the inner layer lies under
    # the place where plan_fanout gave C406 a via of its own, and the autorouter did not join the pad)
    vin = (41.35, 40.95)
    p.track("3V3", "F.Cu", 0.2, [pad("U11", 6), vin])
    p.track("3V3", "F.Cu", 0.2, [pad("C406", 1), (41.75, 41.35), vin])
    p.via("3V3", *vin, *SUP)

    # inside via (x, y), west via, F.Cu on from the west via; widths 0.1 (TE), 0.15 (LED lines, 40 mA)
    tp, r409 = pad("TP401", 1), pad("R409", 1)
    lines = (("/display/LCD_TE", 13, 0.1, (jx[13], 45.0), [], (33.0, 45.0),
              [(31.75, 45.0), (tp[0] + 0.15, tp[1] + 0.1)]),
             ("/display/LED_K", 19, 0.15, (jx[19], 45.6), [], (33.7, 45.6),
              [(28.4, 45.6), (28.4, 39.45), (r409[0] - 0.275, r409[1] + 0.4)]),
             ("/display/LED_A", 17, 0.15, (jx[17], 47.0), [(39.45, 46.2)], (34.2, 46.2),
              [(26.05, 46.2)]))
    for net, n, w, inner, bend, west, on in lines:
        p.track(net, "F.Cu", w, [(jx[n], jy), inner])
        p.track(net, "B.Cu", w, [inner, *bend, west])
        p.track(net, "F.Cu", w, [west, *on])
        p.via(net, *inner, *SIG)
        p.via(net, *west, *SIG)

    fb = pad("U8", 3)
    p.track("/display/LED_K", "F.Cu", 0.1, [fb, (fb[0], 45.75)])
    p.track("/display/LED_K", "B.Cu", 0.1, [(fb[0], 45.75), (fb[0] + 0.55, 45.2), (28.4, 45.2)])
    p.via("/display/LED_K", fb[0], 45.75, *SIG)
    p.via("/display/LED_K", 28.4, 45.2, *SIG)
    return p
