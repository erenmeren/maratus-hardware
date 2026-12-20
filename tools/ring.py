"""The P4's own neighbourhood (U1 and the parts that must stand at its pins), drawn once in U1's frame.

ring(u1=(x, y), rot=0) returns {ref: (x, y, rotation)} in the form of a group's PLACE (KiCad rotations,
y down, mm). U1 itself is not in it: tools/crit/p4.py adds U1. Everything turns with the chip; rot must be a
multiple of 90. copper(u1, rot, pnet) gives the ring's copper (tracks and vias) on the board in the same way.

Frame. Chip frame = U1 at the origin, rotation 0: pads 1-26 on the west side (pin 1 north), 27-52 south (27 west),
53-78 east (53 south), 79-104 north (79 east); pad pitch 0.35, pad centres 4.875 from the centre, pad ends 4.55 and
5.20, exposed pad (nine 2.1 mm squares at 0 and +-2.7) to +-3.75, courtyard +-5.595 (footprint PCM_Espressif:ESP32-P4,
measured with pcbnew). Each side has a local frame (r outward from the centre, s along the side): pin n of a side sits
at s = 4.375 - 0.35 * (n - first pin). East is the chip frame itself (x = r, y = s); north is east turned by KiCad 90
(x = s, y = -r), west by 180 (x = -r, y = -s), south by 270 (x = -s, y = r). A part's local rotation 0 puts its pad 1
inward (toward the chip).

Rows. First ring: a radial 0402 capacitor has its centre at r 6.51 (courtyard from 5.605, 0.01 off U1's), pad 1 at
6.03 (edge 5.75), the ground pad at 6.99. Second ring: centre r 8.33, pad 1 at 7.85. Between the pad ends (5.20) and
the capacitor pads (5.75) two lanes of 0.1 mm copper fit: L1 at r 5.34 and L2 at r 5.53. Ring vias: r 4.15, between
the pad row and the exposed pad (0.2 mm to both), 0.4/0.2 mm, at least 0.49 mm apart. A via in a pad stands 0.07 mm
toward the part's outer end (filled and capped, free on six layers: docs/research/fab.md A, line 42).

Data (chip frame, rotation 0):
- PARTS {ref: (side, r, s, local rotation)} or ("chip", x, y, rotation).
- FAN: each pin's copper out of its pad (to its capacitor, to a ring via, or a lane outward).
- ESC: what leaves a ring via on B.Cu or In2.Cu, to the edge of the ring (the exits the other groups continue).
- LINKS: inner-layer and B.Cu supply links; FINGERS: In4.Cu VDD_HP fingers (zone copper).
- LANES, OUTLINE, NEIGHBOURS: what the rest of the board must keep.

Sources: footprint sizes from pcbnew (KiCad 9 libraries); distances to meet: common.P4_CAPS (pdn.md section D); rules:
tools/pcb.py rules(); crystal rules: tools/check_layout.py X1-X6; HDG = docs/reference/
esp-hardware-design-guidelines-en-master-esp32p4.pdf. docs/research/ring.md explains every choice.
"""
import math

PITCH = 0.35
PAD_R = 4.875
RING = 4.15
L1, L2 = 5.34, 5.53
SIDES = {"W": (1, 180), "S": (27, 270), "E": (53, 0), "N": (79, 90)}    # first pin, turn of the local frame
KINDS = {   # pad offset along the part's axis, half pad width across, courtyard half sizes (the footprints' F.CrtYd)
    "C0402": dict(pad=0.48, across=0.31, yard=(0.91, 0.46)),
    "R0402": dict(pad=0.51, across=0.32, yard=(0.93, 0.47)),
    "C0603": dict(pad=0.775, across=0.475, yard=(1.48, 0.73)),
    "C0805": dict(pad=0.95, across=0.725, yard=(1.72, 1.0)),
}
R1 = {"C0402": 6.51, "R0402": 6.53, "C0603": 7.08}
R2 = {"C0402": 8.33, "R0402": 8.35, "C0603": 8.90}

PARTS = {
    # East, first ring: pins 77 ... 54 in pin order, nearest capacitor first, then pin 51's 100 nF (via-fed)
    "C228": ("E", R1["C0603"], -6.33, 0),   # 77 10u 0603 (north-east corner square), on 77's copper
    "C250": ("E", R1["C0402"], -5.14, 0),   # 77 3V3 1u (lane L1 north)
    "C249": ("E", R1["C0402"], -4.22, 0),   # 76 VDD_HP 4.7u (lane L2 north), VDD_HP via in pad 1
    "C247": ("E", R1["C0402"], -3.30, 0),   # 75 3V3 1u (straight)
    "C224": ("E", R1["C0402"], -2.38, 0),   # 73 VDD_MIPI 1u (straight)
    "C223": ("E", R1["C0402"], -1.46, 0),   # 72 VDD_PSRAM 1u (lane L2 south), In2 via in pad 1
    "C222": ("E", R1["C0402"], -0.54, 0),   # 71 VDD_FLASH 1u (lane L1 south)
    "C246": ("E", R1["C0402"], 0.38, 0),    # 67 VDD_PSRAM 1u (lane L1 south), In2 via in pad 1
    "C221": ("E", R1["C0402"], 1.30, 0),    # 67 100n, bridged to C246
    "C220": ("E", R1["C0402"], 2.22, 0),    # 62 3V3 1u (lane L1 south)
    "C218": ("E", R1["C0402"], 3.14, 0),    # 59 VDD_PSRAM 1u (lane L1 south), In2 via in pad 1
    "C219": ("E", R1["C0402"], 4.06, 0),    # 59 100n, bridged to C218
    "C245": ("E", R1["C0402"], 4.98, 0),    # 54 VDD_HP 4.7u (lane L1 south), VDD_HP via in pad 1
    "C217": ("E", R1["C0402"], 5.90, 0),    # 54 100n, bridged to C245
    "C215": ("E", R1["C0402"], 6.82, 0),    # 51 3V3 100n, fed from 51's ring via on B.Cu

    # East, second ring
    "C227": ("E", R2["C0402"], -3.90, 0),   # 76 100n, VDD_HP via (In2 from C203)
    "C226": ("E", R2["C0402"], -2.98, 0),   # 75 100n, 3V3 via
    "C225": ("E", R2["C0402"], -2.06, 0),   # 74 VDDO_4 1u, F.Cu from pin 74 between C247 and C224
    "R215": ("E", R2["R0402"], -1.13, 180),  # TP_GPIO36 pull-up, pad 2 (signal) inward, via in both pads
    "R214": ("E", R2["R0402"], -0.19, 180),  # RMII_TXD1 pull-up, the same
    # North, first ring (chip x = s)
    "C229": ("N", R1["C0402"], 5.14, 0),    # 77 100n, round the corner on 77's lane
    "C248": ("N", R1["C0603"], 3.41, 0),    # 75 10u 0603, 3V3 via
    "C230": ("N", R1["C0402"], 2.22, 0),    # 85 3V3 1u (straight)
    "C251": ("N", R1["C0402"], 0.175, 0),   # 91 VDD_HP 4.7u (straight), VDD_HP via in pad 1
    "C232": ("N", R1["C0402"], -0.77, 0),   # 96 3V3 1u (lane L1 east)
    "R205": ("N", R1["R0402"], -1.70, 0),   # 99 XTAL_N series 0R (lane L1 east)
    "R204": ("N", R1["R0402"], -2.64, 0),   # 100 XTAL_P series 0R (lane L1 east)
    "C233": ("N", R1["C0402"], -3.57, 0),   # 101 3V3 1u (straight)
    "C235": ("N", R1["C0402"], -4.49, 0),   # 102 3V3 1u (lane L1 west)
    "C234": ("N", R1["C0603"], -5.68, 0),   # 102 10u 0603, bridged to C235
    "C231": ("N", R2["C0402"], 0.175, 0),   # 91 100n behind C251, VDD_HP via (In4 round C251's ground via)
    # West, first ring (chip y = -s)
    "C204": ("W", R1["C0603"], 2.89, 0),    # 9 10u 0603, bridged to C205
    "C205": ("W", R1["C0402"], 1.70, 0),    # 9 3V3 1u (straight)
    "C243": ("W", R1["C0402"], -2.44, 0),   # 20 USBC_CC2_SENSE filter (straight)
    "C206": ("W", R1["C0402"], -3.36, 0),   # 21 3V3 1u (lane L1 south)
    "C244": ("W", R1["C0402"], -4.375, 0),  # 26 VDD_HP 4.7u (straight), VDD_HP via in pad 1
    "C208": ("W", R1["C0402"], -5.295, 0),  # 26 100n, bridged to C244
    # West, second ring: the other three ADC filters (17 ACC_ID_ADC, 18 VSYS_SENSE, 19 USBC_CC1_SENSE)
    "C240": ("W", R2["C0402"], -0.70, 0),
    "C241": ("W", R2["C0402"], -1.62, 0),
    "C242": ("W", R2["C0402"], -2.54, 0),
    # South, first ring (chip x = -s)
    "C209": ("S", R1["C0402"], 3.425, 0),   # 30 VDD_FLASH 1u (straight); B.Cu link from 71 lands in its pad 1
    "R216": ("S", R1["R0402"], 1.925, 0),   # 34 DSI_REXT 4.02k (straight)
    "C212": ("S", R1["C0402"], 0.395, 0),   # 41 VDD_MIPI 100n, bridged to C213
    "C213": ("S", R1["C0402"], -0.525, 0),  # 41 VDD_MIPI 1u (straight)
    "C211": ("S", R1["C0402"], -1.445, 0),  # 41 10n, bridged to C213; In2 link from 73 lands in its pad 1
    "C214": ("S", R1["C0402"], -2.75, 0),   # 51 10n nearest (decision D2's row order), fed from 51's ring via on B.Cu
    "C216": ("S", R2["C0603"] + 0.01, -2.60, 0),   # 51 4.7u 0603 behind C214, fed on B.Cu past C214's ground via
    "R702": ("S", R1["R0402"], -4.17, 180),  # USBC_DN 22R, pad 2 (P4 side) inward
    "R701": ("S", R1["R0402"], -5.12, 180),  # USBC_DP 22R, pad 2 (P4 side) inward
    "C210": ("S", R2["C0402"], 3.425, 0),   # 30 100n behind C209, B.Cu from C209's via
    "R217": ("S", R2["R0402"] + 0.01, -1.35, 0),   # 48 CSI_REXT (DNP) behind C211, B.Cu from 48's ring via
    # North-west corner: P4_EN's RC, B.Cu from 103's ring via
    "C239": ("chip", -6.88, -6.51, 90),     # pad 1 (P4_EN) south, via in pad 1
    "R213": ("chip", -7.81, -6.53, 270),    # pad 2 (P4_EN) south, pad 1 (3V3) north with a via
    # 40 MHz crystal north of pins 99/100
    "Y1": ("chip", -2.20, -11.20, 0),       # pad 1 XTAL_P_X south-west, pad 3 XTAL_N_X north-east
    "C236": ("chip", -5.21, -10.35, 180),   # XTAL_P_X load, pad 1 east
    "C237": ("chip", -1.10, -14.02, 90),    # XTAL_N_X load north of Y1's pad 3, pad 1 south (east of Y1: RMII)
    # Core converter at the corner of pins 76-79 (HDG p.24): tools/crit/dcdc.py's arrangement, 1.5 mm further north
    "U4": ("chip", 6.70, -12.60, 180),
    "L201": ("chip", 10.30, -13.40, 270),
    "C202": ("chip", 6.15, -15.25, 0),
    "C203": ("chip", 10.80, -9.55, 0),
    "R202": ("chip", 5.70, -10.20, 0),
    "R201": ("chip", 5.70, -9.07, 180),
    "C201": ("chip", 5.70, -7.94, 180),
}
KIND = {r: ("R0402" if r.startswith("R") else "C0402") for r in PARTS}
KIND.update({r: "C0603" for r in ("C228", "C248", "C234", "C204", "C216", "C202")})
KIND.update({"C203": "C0805", "U4": "SOT23-5", "L201": "L1008", "Y1": "XTAL3225"})

# ---------------------------------------------------------------------------------------------------------- geometry


def turn(x, y, deg):
    """KiCad's rotation (y down)."""
    a = math.radians(deg)
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


def side_of(n):
    return "W" if n <= 26 else "S" if n <= 52 else "E" if n <= 78 else "N"


def s_of(n):
    return 4.375 - PITCH * (n - SIDES[side_of(n)][0])


def loc(side, r, s):
    return turn(r, s, SIDES[side][1])


def pin(n, r=PAD_R):
    return loc(side_of(n), r, s_of(n))


def part_chip(ref):
    p = PARTS[ref]
    if p[0] == "chip":
        return p[1], p[2], p[3] % 360
    side, r, s, rot = p
    x, y = loc(side, r, s)
    return x, y, (rot + SIDES[side][1]) % 360


def pad_xy(ref, n, out=0.0):
    """Centre of a two-pad part's pad n in the chip frame, moved by `out` toward that pad's outer end."""
    x, y, rot = part_chip(ref)
    sign = -1 if str(n) == "1" else 1
    dx, dy = turn(sign * (KINDS[KIND[ref]]["pad"] + out), 0.0, rot)
    return x + dx, y + dy


def pad_local(ref, n):
    side, r, s, rot = PARTS[ref]
    d = KINDS[KIND[ref]]["pad"] * (-1 if str(n) == "1" else 1)
    dr, ds = turn(d, 0.0, rot)
    return side, r + dr, s + ds


def width(net, layer="F.Cu"):
    """critical.W100 / W50 / W90 on the outer layers, W100_IN / W50_IN on the inner signal layer."""
    n, inner = net or "", layer == "In2.Cu"
    if "DSI_" in n:
        return 0.1082 if inner else 0.1041
    if "SDIO_" in n:
        return 0.1349 if inner else 0.1509
    if n.endswith(("USB_DP", "USB_DN", "USBC_DP", "USBC_DN")):
        return 0.1356
    return 0.1


# ---------------------------------------------------------------------------------------------------------- fan-out
# ("cap", ref, lane): to pad 1 of ref, lane None = straight, 1/2 = along L1/L2. ("via", s, layer): to a ring via at
# local s. ("lane", s_out, r_end): a signal out on F.Cu, jogged to s_out in the band, to r_end.
FAN = {
    54: [("cap", "C245", 1)], 55: [("via", 4.15, "B.Cu")], 56: [("via", 3.66, "B.Cu")], 57: [("via", 3.17, "B.Cu")],
    58: [("via", 2.68, "B.Cu")], 59: [("cap", "C218", 1)], 60: [("via", 2.19, "B.Cu")], 61: [("via", 1.70, "B.Cu")],
    62: [("cap", "C220", 1)], 63: [("via", 1.21, "B.Cu")], 64: [("via", 0.72, "B.Cu")], 65: [("via", 0.23, "B.Cu")],
    66: [("via", -0.26, "B.Cu")], 67: [("cap", "C246", 1)], 68: [("via", -0.75, "B.Cu")], 69: [("via", -1.24, "B.Cu")],
    70: [("via", -1.73, "B.Cu")], 71: [("cap", "C222", 1), ("via", -2.22, "B.Cu")], 72: [("cap", "C223", 2)],
    73: [("cap", "C224", None), ("via", -2.71, "In2.Cu")], 75: [("cap", "C247", None)], 76: [("cap", "C249", 2)],
    77: [("cap", "C250", 1)],
    81: [("via", 3.66, "In2.Cu")], 82: [("via", 3.17, "In2.Cu")], 83: [("via", 2.68, "In2.Cu")],
    84: [("via", 2.19, "In2.Cu")], 85: [("cap", "C230", None)], 86: [("via", 1.70, "In2.Cu")],
    87: [("lane", 1.725, 9.0)], 88: [("lane", 1.375, 9.0)], 89: [("lane", 1.025, 9.0)], 90: [("lane", 0.675, 9.0)],
    91: [("cap", "C251", None)], 92: [("via", 0.035, "B.Cu")], 93: [("via", -0.455, "B.Cu")],
    94: [("via", -0.945, "B.Cu")], 95: [("via", -1.435, "B.Cu")], 96: [("cap", "C232", 1)], 97: [("via", -1.925, "B.Cu")],
    99: [("cap", "R205", 1)], 100: [("cap", "R204", 1)], 101: [("cap", "C233", None)], 102: [("cap", "C235", 1)],
    103: [("via", -3.60, "B.Cu")], 104: [("via", -4.15, "B.Cu")],
    1: [("lane", 4.375, 7.6)], 2: [("lane", 4.025, 7.6)], 3: [("lane", 3.675, 7.6)], 6: [("via", 2.625, "B.Cu")],
    9: [("cap", "C205", None)], 10: [("lane", 1.225, 7.6)], 11: [("lane", 0.875, 7.6)], 12: [("lane", 0.525, 7.6)],
    13: [("lane", 0.175, 7.6)], 14: [("lane", -0.175, 7.6)], 15: [("via", -0.525, "B.Cu")], 16: [("via", -1.015, "B.Cu")],
    20: [("cap", "C243", None)], 21: [("cap", "C206", 1)], 22: [("via", -2.68, "B.Cu")], 23: [("via", -3.17, "B.Cu")],
    24: [("via", -3.66, "B.Cu")], 25: [("lane", -3.87, 7.6)], 26: [("cap", "C244", None)],
    27: [("lane", 4.375, 9.6)], 28: [("lane", 4.065, 9.6)], 29: [("lane", 3.875, 9.6)], 30: [("cap", "C209", None)],
    31: [("lane", 2.975, 9.6)], 32: [("lane", 2.625, 9.6)], 33: [("lane", 2.385, 9.6)], 34: [("cap", "R216", None)],
    35: [("lane", 1.282, 9.6)], 36: [("lane", 1.028, 9.6)], 37: [("via", 0.945, "In2.Cu")],
    38: [("via", 0.455, "In2.Cu")], 39: [("via", -0.035, "In2.Cu")], 40: [("via", -0.525, "In2.Cu")],
    41: [("cap", "C213", None)], 48: [("via", -2.50, "B.Cu")], 49: [("lane", -3.325, 9.6)],
    50: [("lane", -3.675, 9.6)], 51: [("via", -3.60, "B.Cu")],
}
VIA_GROUPS = [   # (pins, pitch, lowest s, highest s): ring vias spread so that the largest offset from a pin is least
    ([55, 56, 57, 58, 60, 61, 63, 64, 65, 66, 68, 69, 70, 71, 73], 0.49, -3.05, 4.15),
    ([81, 82, 83, 84, 86], 0.50, 1.0, 3.90),           # SDIO class: 0.1 mm clearance, so 0.50 apart
    ([92, 93, 94, 95, 97], 0.49, -2.6, 0.2),
    ([15, 16], 0.49, -2.0, 0.5), ([22, 23, 24], 0.49, -3.81, -2.0),
    ([37, 38, 39, 40], 0.50, -0.55, 0.956),             # MIPI class: 0.1 mm; where they stood with D1's two beside them
]


def spread(pins, pitch, lo, hi):
    """Via positions (local s) at least `pitch` apart within [lo, hi], each as near its pin as the least largest
    offset allows (bisection on the offset, then a backward bound and a forward pass)."""
    s0 = sorted((s_of(n), n) for n in pins)

    def place(d):
        ub, nxt = {}, hi + pitch
        for s, n in reversed(s0):
            ub[n] = nxt = min(hi, s + d, nxt - pitch)
        out, prev = {}, lo - pitch
        for s, n in s0:
            low = max(prev + pitch, lo, s - d)
            if low > ub[n] + 1e-9:
                return None
            out[n] = prev = min(max(s, low), ub[n])
        return out
    pitch += 0.002                  # margin for the rounding below
    a, b = 0.0, 3.0
    for _ in range(40):
        a, b = (a, (a + b) / 2) if place((a + b) / 2) else ((a + b) / 2, b)
    return {n: round(v, 3) for n, v in place(b + 1e-6).items()}


for _grp in VIA_GROUPS:
    for _n, _v in spread(*_grp).items():
        FAN[_n] = [("via", _v, e[2]) if e[0] == "via" else e for e in FAN[_n]]
ADC = {17: ("C240", -0.95), 18: ("C241", -1.62), 19: ("C242", -2.29)}   # straight to r 7.42, jog, into pad 1
BRIDGES = [("C246", "C221"), ("C218", "C219"), ("C245", "C217"), ("C213", "C212"), ("C213", "C211"),
           ("C205", "C204"), ("C235", "C234"), ("C244", "C208")]

# Escapes from the ring vias, local (r, s) after the via, to the exit at the end. E and W: B.Cu to r 9.8;
# N: RMII and 97 north on B.Cu to r 8.6, SDIO on In2 to r 8.3-8.6; S: DSI on In2 to r 9.6.
ESC = {
    55: [(5.25, 4.40), (9.8, 4.40)], 56: [(5.25, 3.71), (9.8, 3.71)], 57: [(5.25, 3.51), (9.8, 3.51)],
    58: [(5.25, 2.77), (9.8, 2.77)], 60: [(5.25, 2.57), (9.8, 2.57)], 61: [(5.25, 1.87), (9.8, 1.87)],
    63: [(5.25, 1.65), (9.8, 1.65)], 64: [(5.25, 0.95), (9.8, 0.95)], 65: [(5.25, 0.75), (9.8, 0.75)],
    66: [(5.25, -0.20), (7.84, -0.20), (8.30, 0.30), (9.8, 0.30)],             # through R214's via in pad 2
    68: [(5.25, -0.88), (7.30, -0.88), (7.84, -1.14), (8.30, -0.67), (9.8, -0.67)],   # through R215's
    69: [(5.25, -1.83), (7.30, -1.83), (7.55, -1.52), (9.8, -1.52)],
    70: [(5.25, -2.03), (7.30, -2.03), (7.60, -2.50), (9.8, -2.50)],
    81: [(5.4, 3.80), (8.3, 3.80)], 82: [(5.4, 3.03), (8.6, 3.03)], 83: [(5.4, 2.60), (8.6, 2.60)],
    84: [(5.4, 1.84), (8.6, 1.84)], 86: [(5.4, 1.56), (8.6, 1.56)],
    # RMII on N: east under the pad row (the via furthest east nearest the chip), north at x 0.60 ... 1.40 between
    # C251/C231 (x 0.175) and C230 (x 2.275), east of Y1; no crossing
    92: [(4.40, 0.038), (4.40, 1.40), (9.6, 1.40)], 93: [(4.70, -0.454), (4.70, 1.20), (9.6, 1.20)],
    94: [(4.90, -0.946), (4.90, 1.00), (9.6, 1.00)], 95: [(5.10, -1.438), (5.10, 0.80), (9.6, 0.80)],
    97: [(5.30, -1.93), (5.30, 0.60), (9.6, 0.60)],
    103: [(4.75, -3.90), (4.75, -6.50), (5.30, -6.88), (5.96, -6.88)],     # to C239's via
    104: [(9.8, 4.15)],                                     # W local: west along chip y -4.15
    6: [(5.0, 2.35), (9.8, 2.35)], 15: [(5.0, -0.20), (9.8, -0.20)], 16: [(5.0, -1.16), (9.8, -1.16)],
    22: [(5.25, -2.90), (9.8, -2.90)], 23: [(5.25, -3.70), (9.8, -3.70)], 24: [(5.25, -3.92), (9.8, -3.92)],
    37: "pair", 38: "pair", 39: "pair", 40: "pair",
    48: [(4.8, -2.20), (7.50, -2.20), (7.85, -1.35)],       # to R217's via in pad 1
}
ESC_SIDE = {104: "W"}
# local s at the exit (r 9.6): each pair 0.3081 apart, critical.W100_IN + GAP_IN. D1 (35, 36) leaves on F.Cu (FAN),
# because it has to cross the clock on its way to J2.
DSI_LANE = {37: 1.317, 38: 1.008, 39: 0.089, 40: -0.219}
DSI_UPPER = {37: True, 38: False, 39: True, 40: False}     # the line with the larger s

RV = {n: loc(side_of(n), RING, e[1]) for n, es in FAN.items() for e in es if e[0] == "via"}   # ring vias, chip frame
LINKS = [   # chip frame: (net, layer, width, points, note)
    ("VDD_PSRAM", "In2.Cu", 1.0, [(4.95, -1.96), (4.95, 3.64)], "band under the east pad row"),
    ("VDD_PSRAM", "In2.Cu", 0.4, [(4.95, -1.46), (5.96, -1.46)], "spur to C223's via"),
    ("VDD_PSRAM", "In2.Cu", 0.4, [(4.95, 0.38), (5.96, 0.38)], "spur to C246's via"),
    ("VDD_PSRAM", "In2.Cu", 0.4, [(4.95, 3.14), (5.96, 3.14)], "spur to C218's via"),
    ("VDD_MIPI", "In2.Cu", 0.3, [RV[73], (3.55, RV[73][1])], "73's ring via, neck"),
    ("VDD_MIPI", "In2.Cu", 0.6, [(3.55, RV[73][1]), (3.42, -2.45), (3.42, 1.35), (2.90, 1.35)], "down the east side"),
    ("VDD_MIPI", "In2.Cu", 1.0, [(2.90, 1.35), (1.35, 1.35), (1.35, 5.20), (1.445, 5.96)], "under the chip to C211"),
    ("VDD_FLASH", "B.Cu", 0.3, [RV[71], (3.45, RV[71][1]), (3.25, -2.00)], "71's ring via, neck between 70's and 73's"),
    ("VDD_FLASH", "B.Cu", 1.0, [(3.25, -2.00), (2.90, -1.35), (-1.35, -1.35), (-1.35, 1.35), (-3.425, 1.35)],
     "under the chip between the exposed pad's vias"),
    ("VDD_FLASH", "B.Cu", 0.8, [(-3.425, 1.35), (-3.425, 5.96)], "past the west ring vias to C209's via"),
    ("VDD_FLASH", "B.Cu", 0.15, [(-3.425, 5.96), (-2.98, 6.40), (-2.98, 7.40), (-3.425, 7.78)], "to C210's via"),
    ("3V3", "B.Cu", 0.2, [(3.60, 4.15), (3.60, 4.75), (2.75, 5.60), (2.75, 5.96)], "51 to C214's via"),
    ("3V3", "B.Cu", 0.2, [(2.75, 5.96), (3.20, 6.41), (3.20, 7.70), (2.60, 8.065)], "on to C216's via, east of "
     "C214's ground via"),
    ("3V3", "B.Cu", 0.2, [(3.60, 4.75), (5.96, 6.82)], "51 to C215's via"),
    ("VDD_HP", "In2.Cu", 0.4, [(9.78, -9.55), (9.40, -7.30), (9.40, -5.20), (8.40, -4.68)], "U4's output from C203"),
    ("VDD_HP", "In2.Cu", 0.3, [(8.40, -4.68), (6.40, -4.68), (5.96, -4.22)], "between C250's and C249's ground "
     "vias to C249's via"),
    ("VDD_HP", "In2.Cu", 0.3, [(8.40, -4.68), (7.78, -3.90)], "to C227's via"),
    # the core's whole current runs from C203 to C249's via (the In4 area is fed there): the In2 line above alone
    # would drop 29 mV at 1.16 A and run at 191 A/mm2 (check_power). So the part
    # side carries it from C203's pad to two feed vias (FEED_VIAS), and from there two ways lead through the row of
    # ground vias, each on In2.Cu and on B.Cu: the one above (y -4.68) and one north of C250's ground via (y -5.735)
    ("VDD_HP", "F.Cu", 1.0, [(9.85, -9.55), (9.85, -6.60), (9.40, -6.15), (9.40, -5.20)], "C203's pad 1 to the feed "
     "vias"),
    ("VDD_HP", "B.Cu", 0.4, [(9.40, -5.20), (8.40, -4.68)], "first way on the back"),
    ("VDD_HP", "B.Cu", 0.3, [(8.40, -4.68), (6.40, -4.68), (5.96, -4.22)], "first way on the back, to C249's via"),
    ("VDD_HP", "B.Cu", 0.3, [(8.40, -4.68), (7.78, -3.90)], "first way on the back, to C227's via"),
    ("VDD_HP", "In2.Cu", 0.55, [(9.40, -5.735), (6.20, -5.735), (5.96, -4.22)], "second way: between the ground vias "
     "of C228 and C250 and past C228's 3V3 via (0.595 mm from each centre), to C249's via"),
    ("VDD_HP", "B.Cu", 0.55, [(9.40, -5.735), (6.20, -5.735), (5.96, -4.22)], "second way on the back"),
    ("/p4-core/FB_DCDC", "In2.Cu", 0.15, [(4.90, -4.95), (4.60, -5.30), (4.60, -8.20), (5.20, -8.50)],
     "pin 78 to the divider"),
    ("/p4-core/EN_DCDC", "B.Cu", 0.15, [(4.55, -9.50), (6.90, -9.50), (8.30, -10.95)], "pin 79 to U4 pin 1"),
]
FINGERS = [   # In4.Cu VDD_HP zone copper from the area under the chip (box +-4.45) to each VDD_HP capacitor's via
    ("C249", 0.45, [(3.34, -3.35), (4.81, -3.63), (5.96, -4.22)]),   # across the middle of 73's and 81's vias
    # The five north exits (ESC, B.Cu at x 0.6 to 1.4) leave through the same gap of the via row as C251's finger, and
    # In4 is their reference. So that the 50 MHz clock (x 1.2) and TX_EN do not run over the slot between the fingers
    # and the 3V3 plane (check_layout G5), both fingers lie under the three slow exits, a patch of the area reaches
    # north under the corner of the two fast ones, and TX_EN's run lies at y -4.4, over the area (ESC).
    ("north exits", 0.6, [(0.75, -4.55), (1.15, -4.55)]),
    ("C251", 0.4, [(0.65, -3.50), (0.65, -5.55), (0.175, -5.96)]),
    ("C231", 0.3, [(0.175, -5.96), (0.73, -6.40), (0.73, -7.50), (0.175, -7.78)]),
    ("C244", 0.5, [(-3.20, 4.55), (-5.50, 4.55), (-5.96, 4.375)]),   # south of 24's via
    ("C245", 0.5, [(1.50, 3.50), (1.50, 4.90), (5.96, 4.98)]),
]
VDD_HP_AREA = 4.45
FEED_VIAS = ((9.40, -5.735), (9.40, -5.20))    # VDD_HP from the part side down to In2.Cu and B.Cu (LINKS)


def esc_points(n):
    side = ESC_SIDE.get(n, side_of(n))
    v = next(e for e in FAN[n] if e[0] == "via")
    pts = ESC[n]
    if pts == "pair":           # radial to r1 (upper line 4.70, lower 4.557), 45 degrees to the lane, out to r 9.6
        r1 = 4.70 if DSI_UPPER[n] else 4.557
        lane = DSI_LANE[n]
        pts = [(r1, v[1]), (r1 + abs(lane - v[1]), lane), (9.6, lane)]
    return v[2], [loc(side_of(n), RING, v[1])] + [loc(side, r, s) for r, s in pts]


def tracks(pnet):
    """All of the ring's copper but the vias, chip frame: [(net, layer, width, [(x, y), ...])]. pnet(ref, pad)."""
    out = []

    def add(net, pts, layer="F.Cu", w=None):
        out.append((net, layer, w or width(net, layer), pts))

    for n, entries in FAN.items():
        side, s0, net = side_of(n), s_of(n), pnet("U1", str(n))
        L = lambda r, s, side=side: loc(side, r, s)  # noqa: E731
        for e in entries:
            if e[0] == "via":
                add(net, [L(PAD_R, s0), L(4.55, s0), L(RING, e[1])])
            elif e[0] == "lane":
                s1, r_end = e[1], e[2]
                pts = [L(PAD_R, s0), L(5.25, s0)]
                if abs(s1 - s0) > 1e-6:
                    pts.append(L(5.25 + min(0.25, abs(s1 - s0)), s1))
                add(net, pts + [L(r_end, s1)])
            else:
                ref, lane = e[1], e[2]
                _, pr, ps = pad_local(ref, 1)
                half = KINDS[KIND[ref]]["across"]
                d = ps - s0
                if lane is None:
                    add(net, [L(PAD_R, s0), L(pr, s0)], w=0.2 if abs(d) <= half - 0.1 else 0.1)
                else:
                    se = ps - math.copysign(min(abs(d), half - 0.06), d)
                    r = (L1 + 0.01 if n == 54 else L1) if lane == 1 else L2    # 54's passes USB pad 53 (0.1 mm)
                    add(net, [L(PAD_R, s0), L(r, s0), L(r, se), L(pr, se)])
    for n, (ref, se) in ADC.items():
        s0 = s_of(n)
        _, pr, ps = pad_local(ref, 1)
        pts = [loc("W", PAD_R, s0), loc("W", 7.42, s0)]
        if abs(se - s0) > 1e-6:
            pts.append(loc("W", 7.62, se))
        add(pnet("U1", str(n)), pts + [loc("W", pr, se)])
    for a, b in BRIDGES:
        add(pnet(a, "1"), [pad_xy(a, 1), pad_xy(b, 1)], w=0.2)
    # 74 VDDO_4: out between C247's and C224's pads, then along r 7.42 (between the two rings) into C225's pad 1
    s74 = s_of(74)
    add(pnet("U1", "74"), [pin(74), loc("E", 5.40, s74), loc("E", 5.60, -2.84), loc("E", 7.42, -2.84),
                           loc("E", 7.42, -2.06), pad_xy("C225", 1)])
    # 77: L1 north past the FB via into C229's pad 1, bridged on to C228's pad 1
    add(pnet("U1", "77"), [loc("E", L1, -4.89), (L1, -5.80)])
    add(pnet("U1", "77"), [pad_xy("C229", 1), pad_xy("C228", 1)], w=0.2)
    # 76's 100 nF on F.Cu as well (pdn.md D: no via in its path): out of C249's pad 1 between C249 and C247, into C227
    add("VDD_HP", [loc("E", 6.03, -4.22), loc("E", 6.03, -3.76), loc("E", 7.55, -3.76), pad_xy("C227", 1)], w=0.1)
    # 91's 100 nF the same way: out of C251's pad 1 between C251 and C232, into C231 behind it
    add("VDD_HP", [loc("N", 6.03, 0.175), loc("N", 6.03, -0.30), loc("N", 7.60, -0.30), pad_xy("C231", 1)], w=0.1)
    # 78 FB_DCDC: to the via in the courtyard corner; 79 EN_DCDC: north at x 4.55 past C229 and the divider
    add(pnet("U1", "78"), [pin(78), (4.90, -4.375), (4.90, -4.95)])
    add(pnet("U1", "79"), [pin(79), (4.375, -5.30), (4.55, -5.475), (4.55, -9.50)])
    # 80 SDIO_D2: north at x 4.07 between C248 and EN to its In2 via
    add(pnet("U1", "80"), [pin(80), (4.025, -5.40), (4.07, -5.45), (4.07, -8.55), (4.20, -8.75)])
    # 52/53 USB-C pair into R702 / R701 (no via); 53 leaves pad 53 by its south end
    add(pnet("U1", "52"), [pin(52), (4.375, 5.40), (4.17, 5.60), pad_xy("R702", 2)])
    add(pnet("U1", "53"), [pin(53), (5.12, 4.375), pad_xy("R701", 2)])
    # divider column: C201 pad 2 - R201 pad 2 - R202 pad 1 (FB), and the VDD_HP sense from C203's pad 1
    add("/p4-core/FB_DCDC", [pad_xy("C201", 2), pad_xy("R201", 2), pad_xy("R202", 1)])
    add("VDD_HP", [pad_xy("C203", 1), (9.40, -9.07), pad_xy("R201", 1), pad_xy("C201", 1)])
    add("/P4_EN", [pad_xy("C239", 1), pad_xy("R213", 2)])
    # U4 (TLV62569, rot 180: pins 1 EN, 2 GND, 3 SW east; 4 VIN, 5 FB west). tlv62569.pdf p.13 section 10.1: input
    # capacitor, inductor and output capacitor close, power copper short and wide, FB away from SW.
    add("/p4-core/VDD_HP_SW", [U4P[3], (9.0, U4P[3][1]), (9.5, -14.05)], w=0.8)      # SW to L201 pad 1
    add("3V3", [(5.375, -15.25), (5.475, -15.25), (5.475, U4P[4][1])], w=0.65)        # C202 pad 1 to VIN
    for vx in C202_VIAS:
        add("3V3", [(vx, -16.25), (vx, -15.25)], w=0.65)                              # from the In4 plane
    add("GND", [(6.925, -15.25), (6.70, -15.25), (6.70, -13.0), (7.10, -12.6), U4P[2]], w=0.4)   # hot loop, under U4
    add("GND", [U4P[2], (8.85, -12.6)], w=0.5)                                       # U4 pin 2 ground via
    add("VDD_HP", [(10.3, -12.325), (9.85, -11.6), (9.85, -9.55)], w=1.0)             # L201 pad 2 to C203 pad 1
    add("/p4-core/FB_DCDC", [pad_xy("R202", 1), (5.19, U4P[5][1])], w=0.15)           # divider to U4 pin 5
    add("/p4-core/EN_DCDC", [(8.30, -10.95), (8.30, U4P[1][1])], w=0.2)               # EN via to U4 pin 1
    # crystal: series resistors to Y1 and the load capacitors (XTAL_N east of Y1's pad 2)
    y1 = PARTS["Y1"]
    p1, p3 = (y1[1] - 1.1, y1[2] + 0.85), (y1[1] + 1.1, y1[2] - 0.85)
    add("/p4-core/XTAL_P_X", [pad_xy("R204", 2), (-2.64, -8.40), (p1[0], -9.40), p1])
    add("/p4-core/XTAL_P_X", [p1, pad_xy("C236", 1)])
    add("/p4-core/XTAL_N_X", [pad_xy("R205", 2), (-1.70, -8.40), (0.05, -9.90), (0.05, -11.60), (-0.15, -12.05), p3])
    add("/p4-core/XTAL_N_X", [p3, pad_xy("C237", 1)])
    for n in ESC:
        layer, pts = esc_points(n)
        net = pnet("U1", str(n))
        add(net, pts, layer=layer, w=0.1 if layer == "B.Cu" else None)
    for net, layer, w, pts, _ in LINKS:
        add(net, pts, layer=layer, w=w)
    return out


U4P = {1: (7.837, -11.65), 2: (7.837, -12.6), 3: (7.837, -13.55), 4: (5.562, -13.55), 5: (5.562, -11.65)}   # U4 pads
C202_VIAS = (5.075, 5.725)      # x of the two 3V3 vias north of C202 (y -16.25), as on today's board (crit/dcdc.py)

SUPPLY_VIA = {   # pad 1 vias of capacitors: where they go
    "C249": "In4 VDD_HP finger, In2 from C203", "C245": "In4 VDD_HP finger", "C251": "In4 VDD_HP finger",
    "C244": "In4 VDD_HP finger", "C227": "In2 VDD_HP from C203", "C231": "In4 VDD_HP finger",
    "C223": "In2 VDD_PSRAM band", "C246": "In2 VDD_PSRAM band", "C218": "In2 VDD_PSRAM band",
    "C211": "In2 VDD_MIPI link from 73", "C209": "B.Cu VDD_FLASH link from 71", "C210": "B.Cu VDD_FLASH from C209",
    "C215": "B.Cu from 51's ring via, In4 3V3", "C214": "B.Cu from 51's ring via, In4 3V3",
    "C216": "B.Cu from 51's ring via, In4 3V3", "C228": "In4 3V3", "C247": "In4 3V3", "C226": "In4 3V3",
    "C248": "In4 3V3", "C220": "In4 3V3", "C230": "In4 3V3", "C232": "In4 3V3", "C233": "In4 3V3", "C235": "In4 3V3",
    "C205": "In4 3V3", "C206": "In4 3V3", "C239": "B.Cu from 103's ring via", "C203": "In2 VDD_HP to the ring",
}
BIG = ("VDD_HP", "PSRAM", "MIPI", "FLASH")     # 0.45 mm vias (the Power class)
NO_GND = {"C201"}
GND_SHIFT = {"C212": 0.11, "C213": -0.11}       # ground via moved across its pad (room for the DSI D0 pair)
R_VIAS = (("R216", 2, "GND"), ("R217", 2, "GND"), ("R202", 2, "GND"), ("R217", 1, "48's B.Cu"),     # resistor pads with a via
          ("R214", 2, "RMII_TXD1 on B.Cu"), ("R215", 2, "TP_GPIO36 on B.Cu"), ("R214", 1, "In4 3V3"),
          ("R215", 1, "In4 3V3"), ("R213", 1, "In4 3V3"))


def vias(pnet):
    """Vias of the ring, chip frame: [(net, x, y, diameter, drill, what)]."""
    out = []
    for n, entries in FAN.items():
        for e in entries:
            if e[0] == "via":
                x, y = loc(side_of(n), RING, e[1])
                out.append((pnet("U1", str(n)), x, y, 0.4, 0.2, f"ring via of pin {n} to {e[2]}"))
    for ref in PARTS:
        if KIND[ref] not in KINDS:
            continue
        x, y, rot = part_chip(ref)
        if ref.startswith("C") and ref not in NO_GND:
            gx, gy = pad_xy(ref, 2, 0.07)
            if ref in GND_SHIFT:
                dx, dy = turn(0.0, GND_SHIFT[ref], rot)
                gx, gy = gx + dx, gy + dy
            out.append(("GND", gx, gy, 0.4, 0.2, f"{ref} ground via in pad 2"))
        if ref in SUPPLY_VIA:
            px, py = pad_xy(ref, 1, 0.07)
            d = 0.45 if any(b in SUPPLY_VIA[ref] for b in BIG) else 0.4
            out.append((pnet(ref, "1"), px, py, d, 0.2, f"{ref} pad 1: {SUPPLY_VIA[ref]}"))
    for ref, n, why in R_VIAS:
        x, y = pad_xy(ref, n)
        out.append((pnet(ref, str(n)), x, y, 0.4, 0.2, f"{ref} pad {n}: {why}"))
    out += [
        (pnet("U1", "78"), 4.90, -4.95, 0.4, 0.2, "FB_DCDC via in the courtyard corner, In2 to the divider"),
        (pnet("U1", "78"), 5.20, -8.50, 0.4, 0.2, "FB_DCDC up into the divider column"),
        (pnet("U1", "79"), 4.55, -9.50, 0.4, 0.2, "EN_DCDC down to B.Cu"),
        (pnet("U1", "79"), 8.30, -10.95, 0.4, 0.2, "EN_DCDC up beside U4 pin 1"),
        (pnet("U1", "80"), 4.20, -8.75, 0.4, 0.2, "SDIO_D2 to In2"),
        ("GND", 8.85, -12.6, 0.4, 0.2, "U4 pin 2 ground"),
    ] + [("3V3", vx, -16.25, 0.45, 0.2, "U4 input: In4 3V3 to C202") for vx in C202_VIAS]
    out += [("VDD_HP", x, y, 0.45, 0.2, "VDD_HP feed via, F.Cu to In2.Cu and B.Cu") for x, y in FEED_VIAS]
    for i in (-1, 0, 1):        # exposed pad: one ground via in each square, three more at the DSI side, one north
        for j in (-1, 0, 1):
            out.append(("GND", 2.7 * i, 2.7 * j, 0.4, 0.2, "exposed-pad via"))
    for x, y in ((-1.95, 3.35), (-0.75, 3.35), (0.30, 3.35), (1.95, -3.35)):
        out.append(("GND", x, y, 0.4, 0.2, "exposed-pad return via"))
    # more return vias beside the ring vias of SDIO and RMII (check_layout G4: a ground via within 1.0 mm), where
    # neither In2.Cu copper nor an In4.Cu finger is in the way: none fits for SDIO_D3 (C249's finger) and for
    # RMII_TXD0 / TXD1 (the VDD_MIPI link on In2.Cu)
    for x, y in ((-1.20, -3.50), (-0.20, -3.50), (2.60, -3.65), (3.55, 2.10), (3.55, 3.00)):
        out.append(("GND", x, y, 0.4, 0.2, "exposed-pad return via (SDIO, RMII)"))
    # SDIO_D2's ring via (4.20, -8.75): the return via stands between the In2.Cu lines of SDIO_D3 and SDIO_D2 as the
    # group north draws them (tools/crit/north.py)
    out.append(("GND", 3.78, -9.20, 0.4, 0.2, "return via (SDIO_D2)"))
    y1 = PARTS["Y1"]
    out += [("GND", y1[1] + 1.1, y1[2] + 0.85, 0.4, 0.2, "Y1 pad 2 ground (via in pad)"),
            ("GND", y1[1] - 1.1, y1[2] - 0.85, 0.4, 0.2, "Y1 pad 4 ground (via in pad)")]
    return out


def via_pads():
    """(ref, pad number) of the ring's pads that hold a via of their own net (vias())."""
    out = [(ref, "2") for ref in PARTS if KIND[ref] in KINDS and ref.startswith("C") and ref not in NO_GND]
    return out + [(ref, "1") for ref in SUPPLY_VIA] + [(ref, str(n)) for ref, n, _ in R_VIAS] + [("Y1", "2"), ("Y1", "4")]


def copper(u1, rot, pnet):
    """tracks() and vias() moved onto the board: U1 at u1, turned by rot."""
    mv = lambda p: to_board(u1, rot, *p)  # noqa: E731
    return ([(n, l, w, [mv(p) for p in pts]) for n, l, w, pts in tracks(pnet)],
            [(n, *mv((x, y)), d, h, what) for n, x, y, d, h, what in vias(pnet)])


# ------------------------------------------------------------------------------------- data for the rest of the board
LANES = {   # chip frame, rotation 0; exits are where the ring's copper ends and the other groups continue it
    "E": [
        "53/52 USBC_DP/DN: F.Cu from the pads' south ends straight into R701/R702 (S side), no via.",
        "54, 59, 62, 67, 71, 72, 73, 75, 76, 77 (supply): F.Cu into the first-ring capacitors, 0.1-0.2 mm, lanes "
        "L1/L2 in the band r 5.20-5.75 (ring.md, corner table). 72, 67, 59 VDD_PSRAM: In2 band 1.0 mm at x 4.95.",
        "74 VDDO_4: F.Cu between C247's and C224's pads (y -2.84), along x 7.42 into C225 (second ring), no via.",
        "55-58, 60, 61, 63-65, 69, 70 (TP_GPIO26/27, RMII_CRS_DV, RXD0, RXD1, ETH_MDC, TP_GPIO32/33, RMII_TXD0, UART0): "
        "ring vias at x 4.15 (y 4.07 ... -1.83) to B.Cu, east two per gap between the capacitors' via columns; exits "
        "B.Cu at x 9.8, y 4.40, 3.71, 3.51, 2.77, 2.57, 1.87, 1.65, 0.95, 0.75, -1.52, -2.50.",
        "66 RMII_TXD1, 68 TP_GPIO36: ring vias to B.Cu, through the vias in R214's and R215's pad 2 (second ring, "
        "pull-ups to 3V3), exits B.Cu at x 9.8, y 0.30 and -0.67.",
        "71 VDD_FLASH: ring via (4.15, -2.32) to B.Cu, 1.0 mm link under the chip into C209 (pin 30). 73 VDD_MIPI: "
        "ring via (4.15, -2.82) to In2, link under the chip into C211 (pin 41).",
        "78 FB_DCDC: via (4.90, -4.95) in U1's courtyard corner, In2 north to the divider (via at (5.20, -8.50)).",
    ],
    "N": [
        "79 EN_DCDC: F.Cu north at x 4.55 to a via at (4.55, -9.50), B.Cu to (8.30, -10.95), F.Cu into U4 pin 1.",
        "80 SDIO_D2: F.Cu north at x 4.07 to an In2 via at (4.20, -8.75); exit In2 there.",
        "81-84, 86 SDIO_D3/CMD/CLK/D0/D1: ring vias (x 3.90 ... 1.89, 0.50 apart for the SDIO class) to In2, north "
        "between the capacitors' vias; exits In2 at y -8.3 (x 3.80) and -8.6 (x 3.03, 2.60, 1.84, 1.56).",
        "87-90 C5_EN/BOOT/U0RXD/U0TXD: F.Cu north between C230 and C251, exits F.Cu at y -9.0 (x 1.725 ... 0.675).",
        "91 VDD_HP: C251 straight, VDD_HP via in its pad, In4 finger to the area; C231 behind it on F.Cu and the finger.",
        "92-95, 97 (RMII_TX_EN, RMII_REF_CLK, ETH_PHY_RST_N, ETH_MDIO, TP_GPIO53): ring vias (x 0.04 ... -1.93) to "
        "B.Cu, east under the pad row (y -4.4 ... -5.3), north at x 1.40, 1.20, 1.00, 0.80, 0.60 between C251/C231 "
        "and C230, east of Y1; exits B.Cu at y -9.6. Free on B.Cu north of there between x 0.45 and 1.55 up to y -14.5.",
        "97 leaves pin 97 inward to its ring via (away from pin 99); 98 has no copper.",
        "99/100 XTAL_N/P: F.Cu L1 east into R205/R204, north to Y1 (XTAL_N round Y1's east side); no via (X1).",
        "103 P4_EN: ring via to B.Cu, west to C239's via (C239 and R213 in the north-west corner). 104 C5_WAKE: ring "
        "via at the corner, B.Cu west; exit B.Cu at x -9.8, y -4.15.",
    ],
    "W": [
        "1-3 TP_GPIO1, LCD_BL_PWM, LCD_RST_N and 10-14 SERVICE_BTN_N, ACC_IO1/2, ACC_INT_N, ACC_PWR_EN: F.Cu straight "
        "west (no capacitor in front of them), exits F.Cu at x -7.6. 4, 5, 7, 8: not connected.",
        "6 BUZZER_PWM, 15 ACC_PWR_FLT_N, 16 PWR_SRC_ST, 22-24 TP_GPIO20-22: ring vias to B.Cu, west; exits B.Cu at "
        "x -9.8, y -2.35, 0.20, 1.16, 2.90, 3.70, 3.92.",
        "17-19 ADC lines: F.Cu straight to x -7.42, jogged into C240-C242 in the second ring; 20 into C243.",
        "25 ETH_REFCLK_ALT: F.Cu jogged to y 3.87 between C206 and C244, exit F.Cu at x -7.6 (R508, not fitted, "
        "stands outside the ring).",
        "26 VDD_HP: C244 straight, VDD_HP via in its pad, In4 finger round the south-west corner.",
    ],
    "S": [
        "27-29, 31-33 flash: F.Cu lanes jogged to x -4.375, -4.065, -3.875 | -2.975, -2.625, -2.385, either side of "
        "C209/C210 (supply pin 30); exits F.Cu at y 9.6.",
        "30 VDD_FLASH: C209 straight (no via between pin and capacitor); the B.Cu link from 71 lands in C209's pad.",
        "34 DSI_REXT: R216 straight, ground via in its pad 2.",
        "35/36 DSI D1: F.Cu, jogged to x -1.282/-1.028, south through the 0.9 mm between R216's and C212's pads, "
        "over the clock's inner lane; exit F.Cu at y 9.6 (the lanes reach J2 in the mirrored order: D1 crosses the "
        "clock on F.Cu and goes down after it).",
        "37-40 DSI CLK/D0: ring vias (x -0.96 ... 0.55, 0.50 apart for the MIPI class) to In2, south as pairs "
        "between the capacitors' ground vias; exits In2 at y 9.6: CLK x -1.317/-1.008, D0 -0.089/0.219.",
        "41 VDD_MIPI: C213 straight, C212 and C211 bridged; the In2 link from 73 lands in C211's pad.",
        "42-47: not connected (CSI). 48 CSI_REXT: ring via at x 2.50 to B.Cu, to R217 (DNP) behind C211.",
        "49/50 ACC_USB_DN/DP: F.Cu straight south, no via; exits F.Cu at y 9.6 (x 3.325, 3.675).",
        "51 3V3: ring via at x 3.60 to B.Cu; C214 (10 nF) in the first ring, C216 behind it, C215 on the east column.",
        "52/53 USBC_DN/DP: through R702/R701 (first ring), exits at their pad 1 (y 7.04, x 4.17 and 5.12) on F.Cu.",
    ],
}

OUTLINE = {   # chip frame, rotation 0: the ring's courtyards (pcbnew boxes) per side, the copper beyond them, and the
    # depth beyond the box that the rest of the board keeps free of other parts' vias and F.Cu where the exits go on
    "E": dict(box=(5.555, -7.105, 9.325, 7.325), copper_to=9.85, keep=1.5,
              note="first ring x 5.555-7.465 from y -7.105 (C228) to 7.325 (C215); second ring (C225-C227, R214, "
                   "R215) to x 9.325; B.Cu exits at x 9.8 between y -2.5 and 4.4"),
    "N": dict(box=(-8.325, -16.025, 12.545, -5.555), copper_to=-16.575, keep=1.0,
              note="first ring to y -8.6; crystal block x -6.12 ... -0.1, y -14.93 ... -9.45 (Y1, C236, C237); U4 block "
                   "x 4.6 ... 12.55, y -16.03 ... -7.4 with C202's two 3V3 vias at y -16.25; exits: In2 SDIO y -8.3/-8.6 "
                   "x 1.56 ... 3.80, F.Cu C5 lines y -9.0 x 0.675 ... 1.725, B.Cu RMII y -9.6 x 0.60 ... 1.40"),
    "W": dict(box=(-9.285, -3.665, -5.555, 5.8), copper_to=-9.85, keep=1.5,
              note="first ring x -5.555 ... -7.465, ADC row (C240-C242) to x -9.285; R213/C239 sit in the north box; "
                   "F.Cu exits at x -7.6, B.Cu at x -9.8"),
    "S": dict(box=(-3.93, 5.555, 5.635, 10.435), copper_to=9.955, keep=2.0,
              note="first ring y 5.555 ... 7.465 from x -3.93 to 5.635; C210, C216, R217 behind to y 10.435; flash "
                   "lanes x -4.4 ... -2.4 (F.Cu), DSI D1 x -1.28/-1.03 (F.Cu), CLK and D0 x -1.32 ... 0.22 (In2) leave "
                   "at y 9.6; USB at x 3.3 ... 5.2 on F.Cu"),
}

NEIGHBOURS = [
    "Nothing else in the boxes of OUTLINE (the north box holds the crystal and the U4 block); the ring's courtyards "
    "are at least 0.01 mm off U1's and off each other.",
    "No other via within r 4.6 of U1's centre, none in the band of the ring's exits (E: x 9.8-11.3, y -2.6 ... 4.5 on "
    "B.Cu; N: x 0.45-4.4 up to y -10.6; S: x -4.5 ... 5.3 down to y 11.6), and nothing on In2 or B.Cu inside Y1's "
    "courtyard (check_layout X3).",
    "PHY: the RMII lines leave on two sides, E (B.Cu at x 9.8: CRS_DV, RXD0, RXD1, MDC, TXD0, TXD1) and N (B.Cu at "
    "y -9.6, x 0.6 ... 1.4: TX_EN, REF_CLK, PHY_RST_N, MDIO). A PHY to the north-east joins both with the least "
    "length; RMII_REF_CLK (50 MHz) should be the shortest.",
    "C5: SDIO leaves north on In2 (x 1.56 ... 3.80, y -8.6, and SDIO_D2 at (4.20, -8.75)), its control lines on F.Cu "
    "at y -9.0 (x 0.675 ... 1.725). Keep In2 north of the ring between x 1.4 and 4.4 for SDIO.",
    "Flash block (U3, R206-R211, R212, C238) south-west, not in the ring: its six lanes leave F.Cu at y 9.6, x -4.4 "
    "... -2.4; the six 0 ohm R206-R211 first, at the lanes (HDG PDF p.15: series footprints on the SPI lines; p.17: "
    "close to the chip's pins), U3 after them, R212 (FLASH_CS pull-up) and C238 (100 nF) at U3's pins 1 and 8 (HDG "
    "PDF p.15). U3's VDD_FLASH comes from the ring's VDD_FLASH via in C210's pad 1 at (-3.43, 7.78).",
    "J2 (DSI): CLK and D0 leave on In2 at y 9.6 between x -1.32 and 0.22, D1 on F.Cu above the clock; J2 south. D1 "
    "goes down to In2 once it has crossed the clock; no other via on the way.",
    "USB: ACC_USB (49/50) and USBC (via R701/R702) leave south at x 3.3 ... 5.2 on F.Cu; J1 and P1 south.",
    "Crystal: L201 (10.3, -13.4) is 12.7 mm from Y1's centre (-2.2, -11.2); no other coil or switching node within "
    "10 mm of Y1. Keep Y1's courtyard free of other nets on every layer (X3), other-net copper 0.3 mm off the "
    "crystal nets (X6), and In1 GND whole under Y1.",
    "U4 (VDD_HP converter) belongs to the ring: its 3V3 input comes from the In4 plane through C202's two vias at "
    "y -16.25; the plane must be whole there.",
    "The 0.6 mm gaps between the exposed pad's squares stay free of vias; In4 under the chip is the VDD_HP area "
    "(box +-4.45) with its five fingers (FINGERS), the rest of In4 3V3.",
]


def ring_parts():
    return {ref: part_chip(ref) for ref in PARTS}


def ring(u1=(0.0, 0.0), rot=0):
    """{ref: (x, y, rotation)} for a group's PLACE, with U1 at u1 turned by rot (a multiple of 90)."""
    if rot % 90:
        raise ValueError("rot must be a multiple of 90")
    out = {}
    for ref, (x, y, r) in ring_parts().items():
        bx, by = to_board(u1, rot, x, y)
        out[ref] = (round(bx, 4), round(by, 4), int((r + rot) % 360))
    return out


def to_board(u1, rot, x, y):
    dx, dy = turn(x, y, rot)
    return u1[0] + dx, u1[1] + dy
