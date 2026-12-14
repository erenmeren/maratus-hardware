"""Core DCDC (U4 TLV62569DBV, 3V3 -> VDD_HP) at the P4's north-east corner.

Data sheet docs/reference/tlv62569.pdf: pinout p.3 (DBV top view: 1 EN, 2 GND, 3 SW, 4 VIN, 5 FB), layout
guidelines p.13 (section 10.1: caps and inductor close, power traces short and wide, cap grounds to power GND,
FB traces away from SW; figure 20: C1 at VIN, L1 at SW, divider at FB). Espressif HDG PDF p.24 (1.4.1 Power Supply).

U4 rot 180: VIN and FB on its west column, SW / GND / EN on its east column. SW points north-east to L201 (2.1 mm
of 0.8 mm copper); C202 (input) sits over VIN with its ground tied to pin 2 under the package body and by vias into
In1; C203 (output) sits under L201's VDD_HP pad. The divider is one column under U4 pin 5 (R202 to GND at the top,
so that its ground via stays north of the B.Cu band y 14..16 of the Ethernet group). FB runs as one line from U4
pin 5 south through the divider to the P4's pin 78; EN runs west of it and enters U4 pin 1 under the body between
pins 4 and 5 (the package's pin order puts FB west of EN, the P4's pins put EN west of FB: one of them must cross).
VDD_HP goes from C203 on 0.8 / 0.6 mm copper east and south of the divider to two vias at the P4's corner, into a
strip on the supply plane (In4.Cu since 2026-12-13, In2.Cu on the four-layer board) that joins the VDD_HP area under
the chip. The strip cannot reach the output capacitor: between y 14 and 16 the Ethernet group's B.Cu tracks need the
3V3 plane under them.
"""
import route

PLACE = {
    "U4": (51.7, 10.4, 180),
    "L201": (55.3, 9.6, -90),     # pin 1 (SW) north, pin 2 (VDD_HP) south
    "C202": (51.15, 7.75, 0),     # 4.7 uF input: pin 1 3V3 west, pin 2 GND east
    "C203": (55.8, 12.95, 0),     # 22 uF output: pin 1 VDD_HP west, pin 2 GND east
    "R202": (50.7, 12.8, 0),      # FB -> GND: pin 1 (FB) west
    "R201": (50.7, 13.93, 180),   # VDD_HP -> FB: pin 2 (FB) west
    "C201": (50.7, 15.06, 180),   # 22 pF across R201: pin 2 (FB) west
}

# VDD_HP strip on the supply plane (critical.SUPPLY) from the corner vias to the area under the chip (x 40.55..49.45, y 17.05..25.95):
# north edge 16.1 (B.Cu tracks of the Ethernet group run up to y 16.0 over the 3V3 plane), south edge 17.1 east of
# the chip's pad row (3V3 vias of pins 75/77 east of the row must still reach the 3V3 plane). It overlaps the area
# under the chip in x 47.9..49.45, y 17.05..17.1 (zones of one net on one layer may not overlap at one priority).
ZONES = [
    ("In4.Cu", "VDD_HP", (47.9, 16.1, 50.8, 17.1)),
]

FB, EN, SW = "/p4-core/FB_DCDC", "/p4-core/EN_DCDC", "/p4-core/VDD_HP_SW"
GV = (0.4, 0.2)
VA, VB = (50.3, 16.23), (50.3, 16.70)   # VDD_HP vias at the corner: B.Cu pad south of y 16.0, F.Cu west of x 50.6


def build(pad):
    p = route.Plan()
    x78, y78 = pad("U1", 78)
    x79, y79 = pad("U1", 79)
    fbx = pad("R202", 1)[0]                      # the FB column: west pads of the divider
    y5 = pad("U4", 5)[1]
    # FB: pin 78 north (west of the VDD_HP vias, east of EN), step east onto the divider's column, north into pin 5
    fx = 49.85
    p.track(FB, "F.Cu", 0.1, route.walk([(fx, y78), (fx, 15.5), (fbx, 15.5 - (fbx - fx)), (fbx, y5 + 0.2)]))
    # EN: pin 79 north, one step east (x >= 49.6 north of y 15.5), north along the west edge, under U4 between
    # pins 4 and 5, into pin 1
    x1, y1 = pad("U4", 1)
    p.track(EN, "F.Cu", 0.1, [(x79, y79), (x79, 15.8), (49.65, 15.525), (49.65, 10.6), (51.4, 10.6),
                              (51.4 + y1 - 10.6, y1), (x1 - 0.45, y1)])
    # SW: U4 pin 3 to L201 pin 1
    x3, y3 = pad("U4", 3)
    lx1, ly1 = pad("L201", 1)
    p.track(SW, "F.Cu", 0.8, [(x3, y3), (53.8, y3), (53.8 + (y3 - ly1 - 0.1), ly1 + 0.1)])
    # 3V3 in: two vias from the plane to C202 pin 1, C202 pin 1 to U4 pin 4
    cx1, cy1 = pad("C202", 1)
    x4, y4 = pad("U4", 4)
    for vx in (cx1 - 0.3, cx1 + 0.35):
        p.via("3V3", vx, cy1 - 1.0, 0.45, 0.2)
        p.track("3V3", "F.Cu", 0.65, [(vx, cy1 - 1.0), (vx, cy1)])   # 25 mil main supply
    p.track("3V3", "F.Cu", 0.65, [(cx1, cy1), (cx1 + 0.1, cy1), (cx1 + 0.1, y4)])
    # hot-loop ground: C202 pin 2 to U4 pin 2 under the body, plus vias at both
    cx2, cy2 = pad("C202", 2)
    x2, y2 = pad("U4", 2)
    p.track("GND", "F.Cu", 0.4, [(cx2, cy2), (51.7, cy2), (51.7, y2 - 0.4), (52.1, y2), (x2 - 0.4, y2)])
    for vy in (cy2 - 0.4, cy2 + 0.4):
        p.via("GND", cx2 + 0.78, vy, *GV)
        p.track("GND", "F.Cu", 0.4, [(cx2, cy2), (cx2 + 0.78, vy)])
    p.via("GND", x2 + 1.01, y2, *GV)
    p.track("GND", "F.Cu", 0.5, [(x2, y2), (x2 + 1.01, y2)])
    # output: L201 pin 2 straight down into C203 pin 1; C203 ground vias
    lx2, ly2 = pad("L201", 2)
    ox1, oy1 = pad("C203", 1)
    p.track("VDD_HP", "F.Cu", 1.0, [(ox1, ly2), (ox1, oy1)])
    ox2, oy2 = pad("C203", 2)
    for vy in (oy2 - 0.4, oy2 + 0.4):
        p.via("GND", ox2 + 0.8, vy, *GV)
        p.track("GND", "F.Cu", 0.4, [(ox2, oy2), (ox2 + 0.8, vy)])
    # VDD_HP out: C203 west and down the east side of the divider, west under it to the corner vias
    p.track("VDD_HP", "F.Cu", 0.8, [(ox1, oy1), (ox1, 13.3), (52.6, 13.3), (52.6, 15.875)])
    p.track("VDD_HP", "F.Cu", 0.6, [(52.6, 15.875), (VA[0], 15.875), VA])
    p.track("VDD_HP", "F.Cu", 0.45, [VA, VB])
    p.via("VDD_HP", *VA, 0.45, 0.2)
    p.via("VDD_HP", *VB, 0.45, 0.2)
    for ref in ("R201", "C201"):                 # sense side of the divider
        rx, ry = pad(ref, 1)
        p.track("VDD_HP", "F.Cu", 0.4, [(rx, ry), (52.6, ry)])
    # R202's ground
    gx, gy = pad("R202", 2)
    p.via("GND", gx + 0.64, gy, *GV)
    p.track("GND", "F.Cu", 0.3, [(gx, gy), (gx + 0.64, gy)])
    return p
