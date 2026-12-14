"""Group p4: the P4's own parts round the chip (decoupling, reference resistors, flash, straps) and the escapes of
the pins the other groups boxed in.

Decoupling per Espressif HDG PDF p.24 (0.1 uF at every supply pin, as close as possible); capacitors per pin from
tools/sheets/p4_core.py. 0402: pads 0.56 x 0.62 at +/-0.48, courtyard 1.91 x 1.01; 0603: pads at +/-0.775.
East side (pins 54..77): a column of 0402s at x 51.27 (pad 1) fed straight from the pins; the pins between them
leave through vias just inside the pad row (x 49.15, between the pad row and the exposed pad, one every 0.7 mm)
or just outside it (x 50.62), and run on B.Cu. South: VDD_MIPI pin 41's three capacitors under the CSI pins,
whose escapes are vias (inner for 42/44/46, a row at y 27.35 for 43/45/47). South-west: the flash U3 (W25Q128JV,
SOIC-8, rot 0) west of the chip, its lines in a staircase and a fan without a crossing (see flash()).
North: C231 at pin 91, C233/C235/C234 at the north group's 3V3 via of pins 101/102. West: pins 9/21 capacitors and a
grid of the west pins' passives. VDD_FLASH is drawn end to end: pin 71 by a B.Cu chord under the chip to pin 30,
the pocket (C210, C209), the flash (C238, R212, TP202). Every pin this group escapes ends in its parts and its test
pad; those connections, the west pins to their grid parts and ETH_REFCLK_ALT (pin 25 to R508) come from the grid
router out/critdev/p4/maze2.py (ROUTED). Left for the autorouter: the long lines from the parts outwards, the CSI
vias, VDD_MIPI's two vias, the flash-side ends of the series resistors' far nets."""
import route
from critical import GVIA, INNER

PLACE = {
    # east side, column A (pad 1 west, at x 51.27): 3V3 pin 77, 3V3 pin 75, VDD_FLASH pin 71, VDD_PSRAM pin 67.
    # Since 2026-12-14 every PSRAM supply pin has a 1 uF on its own F.Cu line, no via between pin and pad
    # (Espressif HDG: 0.1 uF + 1 uF near VDD_PSRAM_0 and VDD_PSRAM_1, 1 uF near VDDO_PSRAM): C223 on pin 67's line,
    # 1.1 mm from the pin, and C218 on pin 59's (below). The 1 uF and not the 100 nF, because tools/check_pdn.py P3
    # gives a peak of 41 mOhm at pin 59 with it and 195 mOhm at 8 MHz with the 100 nF there (the two have nearly
    # the same inductance; at 100 MHz the 100 nF would be 7 % better). C222 (pin 71's 1 uF) stands on pin 71's
    # line. The regulator's output pin 72 reaches C223 through its via and 2.4 mm of the inner link: its 1 uF stood
    # on pin 72's own line from 2026-12-13, with pin 67 two vias and 4.2 mm away, and before that on pin 67's line.
    "C229": (51.75, 17.24, 0), "C226": (51.75, 18.35, 0), "C222": (51.75, 19.9, 0), "C223": (51.75, 20.975, 0),
    # east side, column B (vertical): VDD_HP pin 76 (pad 1 south), VDD_MIPI pin 73 (pad 1 north)
    "C227": (53.36, 17.255, 90), "C224": (53.36, 19.355, -90),
    # between TX_EN (y 17.45) and TXD1 (y 19.4), east of the column: VDDO_4's 1 uF, TXD1's test pad and pull-up
    "C225": (55.15, 18.45, 0), "TP207": (57.75, 18.6, 0), "R214": (59.9, 18.3, 180),
    # south-east: 3V3 pin 62 between TXD0 and MDC; VDD_PSRAM pin 59 (1 uF) on the pin's line between RXD1 and
    # RXD0, which the eth group spreads by 0.13 mm each; VDD_HP pin 54 between CRS_DV and USBC_DP
    "C220": (52.3, 22.4, 0), "C218": (51.75, 23.775, 0), "C217": (51.75, 25.16, 0),
    # south, under the CSI pins: VDD_MIPI pin 41 (100 nF, 10 nF, 1 uF, pad 1 west on pin 41's line), R217 (DNP)
    "C212": (46.23, 27.985, 0), "C211": (46.23, 29.095, 0), "R217": (46.95, 30.215, 180), "C213": (46.23, 31.34, 0),
    # south-west: the flash and its series resistors (see flash()), VDD_FLASH pin 30 and DSI_REXT pin 34 in the
    # pocket south of the flash bundle, VDD_HP pin 26 west of the pin
    "U3": (26.8, 31.805, 0),
    "R206": (34.55, 27.35, 180), "R208": (34.55, 29.05, 180), "R210": (34.55, 32.44, 180),
    "R207": (32.5, 28.2, 180), "R211": (32.5, 31.17, 180), "R209": (32.5, 33.71, 180),
    "C210": (40.5, 29.71, 180), "C209": (40.5, 30.82, 180), "R216": (42.1, 30.2, -90),
    "C208": (38.3, 26.3, 180),
    # VDD_PSRAM's two 100 nF in a row south of R511 (pad 1 north), on the inner link from pin 59's via (C218, a
    # 1 uF, stood between them until 2026-12-14)
    "C219": (54.6, 27.83, -90), "C221": (55.71, 27.83, -90),
    # north: VDD_HP pin 91 (pad 1 south); 3V3 pins 101/102 west of the crystal's resistors, pad 1 east
    "C231": (45.42, 14.8, 90),
    # 3V3 pins 101/102 and 96 in a column just west of the crystal keep-out (NO_F x 39.9), C234 (10 uF) west of it
    "C233": (38.85, 15.15, 180), "C235": (38.85, 14.04, 180), "C232": (38.85, 12.93, 180), "C234": (36.2, 14.6, 180),
    # 3V3 pin 85: in the corridor north of C231 (the line between CMD and CLK leaves no room)
    "C230": (44.85, 10.9, 90),
    # 10 uF of pin 77 (VDD_DCDCC): first F.Cu room for an 0603 north-east of the converter's output capacitor
    "C228": (59.3, 13.0, 0),
    # west: 3V3 pins 9 and 21 (100 nF next to the pin's via), pin 9's 10 uF further out
    "C205": (37.95, 19.925, 180), "C206": (37.95, 24.125, 180),
    # 10 uF of pin 9 upright next to C205, between the grid rows B and E; 10 uF of pin 26 beside C208
    "C204": (35.9, 19.8, -90), "C207": (35.72, 25.95, 0),
    # flash: C238 (100 nF at VCC) between the WP and HOLD lines next to pin 8's via; R212 (CS pull-up) and TP202
    # (VDD_FLASH) west of the flash
    "C238": (32.5, 29.75, 0), "R212": (21.4, 29.4, -90), "TP202": (19.3, 29.4, 0),
    # test pads of the pins this group escapes (pad 1.0 mm, courtyards 0.1 mm or more apart)
    # east and south-east pins: a column in the free strip between the accessory pair and the USB-C pair
    "TP216": (50.0, 33.4, 0), "TP217": (50.0, 35.6, 0), "TP218": (50.0, 37.8, 0), "TP219": (50.0, 40.0, 0),
    "TP208": (50.0, 42.2, 0), "R215": (51.9, 42.2, -90), "TP209": (50.0, 44.4, 0), "TP210": (50.0, 46.6, 0),
    "TP205": (57.1, 30.7, 0), "TP203": (59.0, 28.4, 0),
    # north: C5_BOOT and C5_U0TXD in the corridor north of C237; the north-west escapes west of the crystal
    "TP304": (45.5, 8.3, 0),
    "TP303": (34.65, 9.75, 0), "TP220": (36.75, 9.75, 0), "TP301": (34.65, 11.95, 0), "TP221": (36.75, 11.95, 0),
    "TP206": (27.45, 14.55, 0), "TP211": (29.65, 14.55, 0),
    # west pins 22..24, south-west of the grid
    "TP302": (12.2, 25.9, 0), "TP212": (14.4, 25.9, 0), "TP215": (16.6, 25.9, 0), "TP214": (18.8, 25.9, 0),
    "TP213": (21.0, 25.9, 0), "R117": (23.2, 26.1, 0), "C243": (25.5, 26.1, 180),
}
# West-side pull-ups, series and RC parts in a grid west of the pins' fan-out (x 27.1..36.9, y 15.8..26.6), the
# pad on the P4's line facing east; the autorouter connects them. Rows 1.4 mm apart leave two tracks between rows.
WCOL = (35.9, 33.1, 30.5, 27.9)
WROWS = (16.3, 17.65, 19.1, 20.5, 21.95, 23.3, 24.5, 26.1)     # B, E moved 0.05 mm for C204, G 0.2 mm for C207
WGRID = (("R317", 180, "R301", 0, "C303", 180, "R213", 0),      # C5_WAKE, C5_EN x2, P4_EN
         ("R404", 0, "R411", 180, "C239", 180, "R124", 0),      # pin 3, pin 2, P4_EN x2
         (None, 0, None, 0, "R704", 180, None, 0),              # C204, pin 6 (pins 5, 7: touch, gone 2026-12-12)
         (None, 0, "R706", 0, "C702", 180, "R604", 0),          # C204, pin 10 x2, pin 11
         ("R603", 180, "R606", 0, "R605", 180, "R608", 0),      # pin 11, pin 12 x2, pin 13
         ("R607", 180, "R122", 180, "R123", 0, "R116", 0),      # pin 13, 14, 15, 16
         ("C240", 180, "R602", 0, "R118", 180, "C241", 180),    # pin 17 x2, pin 18 x2
         (None, 0, "R104", 180, "C242", 180, "R106", 180))      # C207, pin 19 x2, pin 20
for _y, _row in zip(WROWS, WGRID):
    for _x, _ref, _rot in zip(WCOL, _row[0::2], _row[1::2]):
        if _ref:
            PLACE[_ref] = (_x, _y, _rot)
ZONES = []
NO_B = []
# Pads with their own ground via inside: joined to the ground pour without thermal spokes (tools/pcb.py cmd_import;
# the pour reaches C223's pad from one side only, which KiCad reports as a starved thermal)
VIA_IN_PAD = [("C223", "2"), ("C218", "2")]

PWR = 0.2           # supply track: the widest that enters the P4's 0.2 mm pads
SIG = 0.1
RAIL = 0.4          # VDD_PSRAM's link on the inner signal layer: 0.13 mm or more from the vias beside it
V33 = (0.4, 0.2)
SV = (0.4, 0.2)     # signal escape via
XI = 49.15          # inner via column on the east side: between the pad row (49.55) and the exposed pad (48.75)
FV = (50.55, 19.825)    # VDD_FLASH via on the bend of pin 71's line to C222 (0.3 mm south of pin 72's line)
PV67 = (50.55, 20.975)  # VDD_PSRAM via on pin 67's line to C223
PV72 = (50.65, 19.3)    # VDD_PSRAM via of pin 72 (0.125 mm under pin 73's line): the regulator's output goes down
                        # here to the inner link, which joins it to pin 67's via and pin 59's
PV59 = (50.9, 23.775)   # VDD_PSRAM via on pin 59's line to C218, between RXD1 and RXD0
GP = 0.07               # a ground via in a capacitor's pad 2 stands this far east of the pad's centre (JLCPCB fills
                        # and caps the vias of a six-layer board: docs/layout-brief.md)
V69 = (50.62, 20.42)    # UART0_TXD via just outside the pad row, south of pin 71's line to C222
V74 = (53.95, 18.3)     # VDDO_4 via at C225
V63 = (50.62, 22.3)     # TP_GPIO32 escape via
V62 = (51.15, 22.55)    # 3V3 via of pin 62
V55 = (50.62, 25.1)     # TP_GPIO26 escape via
YIB = 25.65             # inner via row on the bottom side (pad row inner edge 26.05, exposed pad 25.25)
VMS = (45.525, 32.05)   # VDD_MIPI via at the foot of pin 41's line
VF2 = (41.35, 30.35)    # VDD_FLASH via in the pocket south of the flash bundle, between C210 and C209
YF = 31.95              # B.Cu row of VDD_FLASH from the pocket (VF3) to the flash's pin 8
VF3 = (41.35, 31.45)    # VDD_FLASH via under C209 pad 1: the B.Cu gap between VF2 and VF3 is left for ETH_REFCLK_ALT
VR = (42.6, 29.6)       # DSI_REXT via at R216
HP26 = (40.85, 25.65)   # VDD_HP via of pin 26 (plan_fanout's corner via)
VP = (53.85, 27.35)     # VDD_PSRAM via at C219 and C221
YIN = 17.35             # inner via row on the north side
V98 = (42.75, 15.95)    # TP_GPIO54 escape via
V88 = (46.225, 7.4)     # C5_BOOT via at the corridor's north end (2026-12-02: straight up from pin 88, so that
                        # SDIO D1's series part R305 fits east of it)
V207 = (34.25, 25.95)   # VDD_HP via of C207
V96 = (43.25, 15.7)     # 3V3 via of pin 96 (between the crystal keep-out and the MDIO via)


def gnd(p, at, via):
    """GND pad `at` to a GND via at `via`."""
    p.track("GND", "F.Cu", PWR, [at, via])
    p.via("GND", *via, *GVIA)


def east(pad, p):
    u = lambda n: pad("U1", n)
    # 3V3 pin 77 -> C229, 3V3 via north of its pad 1
    p.track("3V3", "F.Cu", PWR, [u(77), (pad("C229", 1)[0], u(77)[1])])
    c = pad("C229", 1)
    p.track("3V3", "F.Cu", PWR, [c, (c[0], 16.6)])
    p.via("3V3", c[0], 16.6, *V33)
    # VDD_HP pin 76 -> C227 (column B), between the pads of C229 and C226
    p.track("VDD_HP", "F.Cu", PWR, [u(76), (pad("C227", 1)[0], u(76)[1])])
    # 3V3 pin 75 -> C226, 3V3 via just outside the pad row
    p.track("3V3", "F.Cu", PWR, [u(75), (50.45, u(75)[1]), (50.62, 18.35), pad("C226", 1)])
    p.via("3V3", 50.62, 18.35, *V33)
    # VDD_MIPI pin 73 -> C224, between the pads of C226 and C223
    p.track("VDD_MIPI", "F.Cu", PWR, [u(73), (pad("C224", 1)[0], u(73)[1])])
    # VDD_PSRAM pin 72 (the regulator's output) -> its via, down to the inner link
    p.track("VDD_PSRAM", "F.Cu", PWR, [u(72), PV72])
    p.via("VDD_PSRAM", *PV72, *SV)
    # VDD_FLASH pin 71 -> C222: east, south-east past FV, east into C222's pad 1
    c = pad("C222", 1)
    p.track("VDD_FLASH", "F.Cu", PWR, [u(71), (50.3, u(71)[1]), FV, (FV[0] + c[1] - FV[1], c[1]), c])
    # VDD_PSRAM pin 67 -> its via (the inner link to pins 72 and 59) -> C223, straight east
    p.track("VDD_PSRAM", "F.Cu", PWR, [u(67), PV67, pad("C223", 1)])
    # inner vias: VDDO_4 pin 74, VDD_PSRAM pin 72, UART0_RXD pin 70, TP_GPIO36 pin 68
    for n, net, w in ((74, "/p4-core/VDDO_4", PWR), (72, "VDD_PSRAM", PWR), (70, "/p4-core/UART0_RXD", SIG),
                      (68, "/p4-core/TP_GPIO36", SIG)):
        x, y = u(n)
        p.track(net, "F.Cu", w, [(x, y), (XI, y)])
        p.via(net, XI, y, *SV)
    # UART0_TXD pin 69: via just outside the pad row, south of pin 71's line
    x, y = u(69)
    p.track("/p4-core/UART0_TXD", "F.Cu", SIG, [(x, y), (V69[0] - (V69[1] - y), y), V69])
    p.via("/p4-core/UART0_TXD", *V69, *SV)
    # ground vias
    gnd(p, pad("C229", 2), (pad("C229", 2)[0], 16.58))
    gnd(p, pad("C226", 2), (52.75, 18.35))
    v = (52.6, 20.02)
    for ref in ("C222", "C224"):
        gnd(p, pad(ref, 2), v)
    # C223: the ground via in its pad 2 (east of it VDD_MIPI's link runs on B.Cu, 0.15 mm from this via)
    g = pad("C223", 2)
    gnd(p, g, (g[0] + GP, g[1]))
    gnd(p, pad("C227", 2), (53.36, 16.3))

    # VDD_FLASH leaves pin 71's line by a via and runs on B.Cu under the chip to pin 30's inner via: west between
    # the inner vias of 72 and 70 (0.1 mm there, on pin 71's row), between the exposed pad's via rows, down at x 42.75
    p.via("VDD_FLASH", *FV, *SV)
    p.track("VDD_FLASH", "B.Cu", SIG, [FV, (FV[0] - (FV[1] - u(71)[1]), u(71)[1]), (48.9, u(71)[1])])
    p.track("VDD_FLASH", "B.Cu", PWR, [(48.9, u(71)[1]), (42.75, u(71)[1]), (42.75, 25.0), (42.1, YIB), (u(30)[0], YIB)])
    # VDD_PSRAM: pin 72's inner via east on B.Cu, and from its via south past pin 67's via to pin 59's via. That link
    # lies on the inner signal layer since 2026-12-13 (six layers), RAIL wide, between two ground planes: half the via
    # length of the way down to B.Cu, and less inductance along the copper (tools/check_pdn.py P3).
    p.via("VDD_PSRAM", *PV67, *SV)
    y72 = u(72)[1]
    p.track("VDD_PSRAM", "B.Cu", SIG, [(XI, y72), PV72])
    p.track("VDD_PSRAM", INNER, RAIL, [PV72, (51.2, y72)])
    p.track("VDD_PSRAM", INNER, RAIL, [(51.2, y72), (51.2, 21.6), (51.75, 22.15), (51.75, 23.4), (51.375, u(59)[1]), PV59])
    p.track("VDD_PSRAM", INNER, RAIL, [(51.2, PV67[1]), PV67])
    # VDD_PSRAM pin 59 -> its via -> C218 (1 uF), straight east; the ground via in C218's pad 2
    p.track("VDD_PSRAM", "F.Cu", PWR, [u(59), PV59, pad("C218", 1)])
    p.via("VDD_PSRAM", *PV59, *SV)
    g = pad("C218", 2)
    gnd(p, g, (g[0] + GP, g[1]))
    # VDDO_4: pin 74's inner via east on B.Cu to a via at C225
    y74 = u(74)[1]
    p.track("/p4-core/VDDO_4", "B.Cu", PWR, [(XI, y74), (XI + 0.375, 18.9), (53.65, 18.9), (53.95, 18.6), V74])
    p.via("/p4-core/VDDO_4", *V74, *SV)
    p.track("/p4-core/VDDO_4", "F.Cu", PWR, [V74, pad("C225", 1)])
    gnd(p, pad("C225", 2), (pad("C225", 2)[0], 17.9))
    # VDD_MIPI: C224's pad 1 is joined to pin 41 by the long group (tools/crit/long.py); the via east of it that was
    # here for the autorouter (VM) dangled once that line was drawn, and went on 2026-11-30.
    # R214 (TXD1 pull-up) and TP207 on the eth group's TXD1 line (y 19.4), stubs without vias
    r = pad("R214", 2)
    p.track("/RMII_TXD1", "F.Cu", SIG, [r, (r[0], 19.4)])
    t = pad("TP207", 1)
    p.track("/RMII_TXD1", "F.Cu", SIG, [t, (t[0], 19.4)])
    r = pad("R214", 1)
    p.track("3V3", "F.Cu", PWR, [r, (60.95, r[1])])
    p.via("3V3", 60.95, r[1], *V33)


def southeast(pad, p):
    u = lambda n: pad("U1", n)
    # TP_GPIO33 (64): inner via, west on B.Cu under the chip; TP_GPIO32 (63): via outside the pad row, the same
    x, y = u(64)
    p.track("/p4-core/TP_GPIO33", "F.Cu", SIG, [(x, y), (XI, y)])
    p.via("/p4-core/TP_GPIO33", XI, y, *SV)
    x, y = u(63)
    p.track("/p4-core/TP_GPIO32", "F.Cu", SIG, [(x, y), (50.45, y), V63])
    p.via("/p4-core/TP_GPIO32", *V63, *SV)
    # 3V3 pin 62 -> via -> C220 (between TXD0 and MDC)
    x, y = u(62)
    p.track("3V3", "F.Cu", PWR, [(x, y), (50.97, y), V62, pad("C220", 1)])
    p.via("3V3", *V62, *V33)
    gnd(p, pad("C220", 2), (53.45, pad("C220", 2)[1]))
    # VDD_HP pin 54 -> C217 (between CRS_DV and USBC_DP); TP_GPIO26 (55) via outside, TP_GPIO27 (56) inner via
    c = pad("C217", 1)
    x, y = u(54)
    p.track("VDD_HP", "F.Cu", PWR, [(x, y), (50.9, y), (51.1, c[1] + 0.19), (c[0], c[1] + 0.19)])
    gnd(p, pad("C217", 2), (52.75, 25.0))
    x, y = u(55)
    p.track("/p4-core/TP_GPIO26", "F.Cu", SIG, [(x, y), (50.45, y), V55])
    p.via("/p4-core/TP_GPIO26", *V55, *SV)
    x, y = u(56)
    p.track("/p4-core/TP_GPIO27", "F.Cu", SIG, [(x, y), (XI, y)])
    p.via("/p4-core/TP_GPIO27", XI, y, *SV)


def south_mipi(pad, p):
    """VDD_MIPI pin 41 with its three capacitors under the CSI pins, CSI escapes, CSI_REXT (pin 48) to R217."""
    u = lambda n: pad("U1", n)
    # pins 42..47 (CSI lanes) are open since the camera connector went (2026-11-30)
    # pin 41: one line down the west edge of the three capacitors' pads 1, a via at its foot for the autorouter
    x, y = u(41)
    p.track("VDD_MIPI", "F.Cu", 0.15, [(x, y), (x, VMS[1])])
    p.via("VDD_MIPI", *VMS, *SV)
    for ref in ("C212", "C211", "C213"):    # C213's via also takes R217's ground
        g = pad(ref, 2)
        gnd(p, g, (47.45, g[1]))
    # CSI_REXT pin 48: straight down at x 47.975 (between the CSI via row and the accessory pair) to R217
    x, y = u(48)
    r = pad("R217", 1)
    p.track("/p4-core/CSI_REXT", "F.Cu", SIG, [(x, y), (x, r[1] - (x - r[0])), r])
    p.track("GND", "F.Cu", PWR, [pad("R217", 2), pad("C213", 2)])


FL = (27, 28, 29, 31, 32, 33)                       # FLASH_CS, Q, WP, HOLD, CK, D: the order on the P4's bottom row
FNET = {27: "CS", 28: "Q", 29: "WP", 31: "HOLD", 32: "CK", 33: "D"}
FRES = {27: "R206", 28: "R207", 29: "R208", 31: "R211", 32: "R210", 33: "R209"}
FPIN = {27: 1, 28: 2, 29: 3, 31: 7, 32: 6, 33: 5}    # W25Q128JV SOIC-8: 1 /CS, 2 DO, 3 /WP, 7 /HOLD, 6 CLK, 5 DI
Y0, X1 = 27.35, 39.5                                # first row of the bundle west; where it fans out
U3C = (26.8, 31.805)                                # flash centre, rot 0: pin 8 at y 29.9, pins 7, 6, 5 below
XA, XB = 34.55, 32.5                                 # series resistors: column A (CS, WP, CK), column B (Q, HOLD, D)


def frows():
    """Row of each flash line after the fan: CS, Q, WP above pin 8 at 0.85 mm, HOLD, CK, D on pins 7, 6, 5."""
    p8 = U3C[1] - 1.905
    return {27: p8 - 2.55, 28: p8 - 1.7, 29: p8 - 0.85, 31: p8 + 1.27, 32: p8 + 2.54, 33: p8 + 3.81}


def flash(pad, p):
    """FLASH_* (pins 27..33 without 30) west in a staircase at 0.35 mm, fanned out to the flash's rows, series 0R
    in two columns, into U3: HOLD, CK, D into the east column, CS, Q, WP over the top and between the columns
    into the west column, so that no line crosses another. VDD_FLASH (pin 30) and DSI_REXT (pin 34) go down
    through inner vias to the pocket south of the bundle: C210, C209, R216."""
    u = lambda n: pad("U1", n)
    rows = frows()
    for i, n in enumerate(FL):
        x, _ = u(n)
        y = Y0 + 0.35 * i
        d = rows[n] - y
        a, b = pad(FRES[n], 1), pad(FRES[n], 2)
        p.track("/p4-core/FLASH_" + FNET[n], "F.Cu", SIG, [u(n), (x, y), (X1, y), (X1 - d, rows[n]), a])
        f = pad("U3", FPIN[n])
        if n in (31, 32, 33):
            end = [f]
        else:
            xv = {27: 24.6, 28: 25.2, 29: 25.8}[n]
            end = [(xv, rows[n]), (xv, f[1]), (f[0] + 0.7, f[1])]
        p.track("/p4-core/FLASH_" + FNET[n] + "_F", "F.Cu", SIG, [b] + end)
    # flash VCC: via at pin 8, B.Cu east to the VDD_FLASH via of the pocket
    v8 = pad("U3", 8)
    vv = (v8[0] + 1.25, v8[1])
    p.track("VDD_FLASH", "F.Cu", PWR, [v8, vv])
    p.via("VDD_FLASH", *vv, *V33)
    p.track("VDD_FLASH", "B.Cu", PWR, [vv, (vv[0] + YF - vv[1], YF), (VF3[0] - 0.5, YF), VF3])
    p.via("VDD_FLASH", *VF3, *V33)
    p.track("VDD_FLASH", "F.Cu", PWR, [VF3, pad("C209", 1)])
    p.track("VDD_FLASH", "F.Cu", PWR, [vv, pad("C238", 1)])
    gnd(p, pad("C238", 2), (34.1, 29.95))
    g = pad("U3", 4)
    gnd(p, g, (g[0] - 1.2, g[1]))
    # VDD_FLASH pin 30: inner via, straight down to the pocket's via on the inner signal layer (B.Cu until 2026-12-13),
    # C210 and C209 on it
    x, y = u(30)
    p.track("VDD_FLASH", "F.Cu", PWR, [(x, y), (x, YIB)])
    p.via("VDD_FLASH", x, YIB, *SV)
    p.track("VDD_FLASH", INNER, 0.3, [(x, YIB), (x, VF2[1] - (x - VF2[0])), VF2])
    p.via("VDD_FLASH", *VF2, *V33)
    c1, c2 = pad("C210", 1), pad("C209", 1)
    p.track("VDD_FLASH", "F.Cu", PWR, [c1, VF2, c2])
    gv = (39.4, 30.27)
    gnd(p, pad("C210", 2), gv)
    gnd(p, pad("C209", 2), gv)
    # DSI_REXT pin 34: inner via, B.Cu down (under the DSI D1 line) to a via at R216
    x, y = u(34)
    p.track("/p4-core/DSI_REXT", "F.Cu", SIG, [(x, y), (x, YIB)])
    p.via("/p4-core/DSI_REXT", x, YIB, *SV)
    p.track("/p4-core/DSI_REXT", "B.Cu", SIG, [(x, YIB), (x, VR[1] - (x - VR[0])), VR])
    p.via("/p4-core/DSI_REXT", *VR, *SV)
    p.track("/p4-core/DSI_REXT", "F.Cu", SIG, [VR, pad("R216", 1)])
    g = pad("R216", 2)
    gnd(p, g, (g[0], g[1] + 0.7))


def west_hp(pad, p):
    """VDD_HP pin 26: C208 (100 nF) west of the pin, under pin 25's line and above the flash bundle."""
    u = lambda n: pad("U1", n)
    x, y = u(26)
    c = pad("C208", 1)
    p.track("VDD_HP", "F.Cu", PWR, [(x, y), (39.2, y), (c[0] + 0.12, c[1] - 0.12)])
    p.track("VDD_HP", "F.Cu", 0.1, [(x, y), HP26])          # as plan_fanout draws it
    p.via("VDD_HP", *HP26, 0.4, 0.2)
    gnd(p, pad("C208", 2), (37.18, c[1]))
    # C207 (10 uF) west of C208 on the same ground via; its VDD_HP pad by a via, B.Cu to pin 26's net (ROUTED)
    gnd(p, pad("C207", 2), (37.18, c[1]))
    a = pad("C207", 1)
    p.track("VDD_HP", "F.Cu", PWR, [a, V207])
    p.via("VDD_HP", *V207, *V33)


def psram_caps(pad, p):
    """C219 and C221 (100 nF each) of VDD_PSRAM in the free strip south of the PHY's series resistors: on the
    inner signal layer from pin 59's via (0.5 mm wide, 0.4 mm from the ground via at (52.75, 25.0); on B.Cu and
    0.2 mm wide until 2026-12-13), a via, one line along their pads 1. C218 stood here until 2026-12-14."""
    p.track("VDD_PSRAM", INNER, 0.5, [PV59, (PV59[0], 24.0), (VP[0], 24.0 + VP[0] - PV59[0]), VP])
    p.via("VDD_PSRAM", *VP, *V33)
    last = pad("C221", 1)
    p.track("VDD_PSRAM", "F.Cu", PWR, [VP, last])
    for ref in ("C219", "C221"):
        g = pad(ref, 2)
        gnd(p, g, (g[0], g[1] + 0.6))


def north(pad, p):
    u = lambda n: pad("U1", n)
    # VDD_HP pin 91 -> C231 straight north (TX_EN on its west, pin 90's line on its east); ground on C237's via
    c = pad("C231", 1)
    p.track("VDD_HP", "F.Cu", PWR, [u(91), (u(91)[0], c[1])])
    p.track("VDD_HP", "F.Cu", 0.2, [u(91), (u(91)[0], 17.4)])           # plan_fanout's via just inside the row
    p.via("VDD_HP", u(91)[0], 17.4, 0.4, 0.2)
    p.track("GND", "F.Cu", PWR, [pad("C231", 2), (45.08, 13.5)])
    # C5_U0TXD (90), C5_BOOT (88): north in the corridor east of C231 to their test pads north of C237
    x, y = u(90)
    # (since 2026-12-13 both step 0.2 mm west past SDIO D1's via to the inner layer at (46.46, 10.5): crit/north.py)
    p.track("/C5_U0TXD", "F.Cu", SIG, [(x, y), (x, 16.3), (46.0, 15.825), (46.0, 11.4), (45.8, 11.2), (45.8, 8.55), (45.75, 8.5)])
    # C5_BOOT: up the corridor's east side to a via; its test pad stands south-west of the grid (ROUTED)
    x, y = u(88)
    p.track("/C5_BOOT", "F.Cu", SIG, [(x, y), (x, 11.175), (x - 0.175, 11.0), (x - 0.175, 10.0), (x, 9.825), V88])
    p.via("/C5_BOOT", *V88, *SV)
    # C230 (100 nF, 3V3 pin 85) in the corridor: its own 3V3 via south, GND via north
    a, b = pad("C230", 1), pad("C230", 2)
    p.track("3V3", "F.Cu", PWR, [a, (a[0], 12.0)])
    p.via("3V3", a[0], 12.0, *V33)
    gnd(p, b, (b[0], 9.8))
    # C5_U0RXD (89), C5_EN (87), TP_GPIO53 (97): inner vias (on to their parts and test pads: ROUTED)
    for n, net in ((89, "/C5_U0RXD"), (87, "/C5_EN"), (97, "/p4-core/TP_GPIO53")):
        x, y = u(n)
        p.track(net, "F.Cu", SIG, [(x, y), (x, YIN)])
        p.via(net, x, YIN, *SV)
    # C5_WAKE (104) and P4_EN (103) leave their pins north-west on F.Cu (ROUTED)
    # 3V3 pin 96: its own via (plan_fanout's default spot is now 0.42 mm from the MDIO via)
    x, y = u(96)
    p.track("3V3", "F.Cu", PWR, [(x, y), (x, 16.3), (V96[0], 16.125), V96])
    p.via("3V3", *V96, *V33)
    # TP_GPIO54 (98): via north of the pad, east of XTAL_N's line (no other way out)
    x, y = u(98)
    p.track("/p4-core/TP_GPIO54", "F.Cu", SIG, [(x, y), (x, 16.1), V98])
    p.via("/p4-core/TP_GPIO54", *V98, *SV)
    # 3V3 pins 101, 102 (north group's via at (41.45, 15.75)) and 96: C233, C235, C232 in a column west of the
    # crystal keep-out; one 3V3 line along their pads 1 (x 39.7, 0.1 mm off NO_F), a 3V3 via between C233 and
    # C235 and one under C232, a GND via west of each pad 2
    a, b, c = pad("C233", 1), pad("C235", 1), pad("C232", 1)
    p.track("3V3", "F.Cu", PWR, [(41.45, 15.75), (41.35, 15.65), (39.7, 15.65), (39.7, c[1])])
    for q in (a, b, c):
        p.track("3V3", "F.Cu", PWR, [(39.7, q[1]), q])
    p.via("3V3", a[0], (a[1] + b[1]) / 2, *V33)
    p.track("3V3", "F.Cu", PWR, [(a[0], (a[1] + b[1]) / 2), (39.7, (a[1] + b[1]) / 2)])
    p.via("3V3", 39.45, 12.4, *V33)
    p.track("3V3", "F.Cu", PWR, [c, (39.45, 12.4)])
    for ref in ("C233", "C235", "C232"):
        g = pad(ref, 2)
        gnd(p, g, (37.75, g[1]))
    # C234 (10 uF, pin 102) west of the column: own 3V3 via north of pad 1, GND via west of pad 2
    c, g = pad("C234", 1), pad("C234", 2)
    p.track("3V3", "F.Cu", PWR, [c, (c[0], 13.75)])
    p.via("3V3", c[0], 13.75, *V33)
    gnd(p, g, (g[0] - 0.75, g[1]))
    # C228 (10 uF, pin 77) north-east of C203: own 3V3 and GND vias
    c, g = pad("C228", 1), pad("C228", 2)
    p.track("3V3", "F.Cu", PWR, [c, (c[0], c[1] - 0.75)])
    p.via("3V3", c[0], c[1] - 0.75, *V33)
    gnd(p, g, (g[0] + 0.75, g[1]))


def west(pad, p):
    """3V3 pins 9 and 21: own via just outside the pin, 100 nF beyond it; C204 (10 uF of pin 9) with own vias."""
    for n, ref in ((9, "C205"), (21, "C206")):
        x, y = pad("U1", n)
        p.track("3V3", "F.Cu", PWR, [(x, y), pad(ref, 1)])
        p.via("3V3", 39.2, y, *V33)
        gnd(p, pad(ref, 2), (36.95, y))
    # C204 (10 uF, pin 9) upright next to C205: 3V3 via north of pad 1, GND via south of pad 2
    a, b = pad("C204", 1), pad("C204", 2)
    p.track("3V3", "F.Cu", PWR, [a, (a[0], a[1] - 0.7)])
    p.via("3V3", a[0], a[1] - 0.7, *V33)
    gnd(p, b, (b[0], b[1] + 0.7))


# Shunt parts of the west grid and the test-pad area: the pad away from the P4's line goes to its own plane via.
SHUNT = {"R411": "GND", "R404": "3V3", "R706": "3V3",
         "C702": "GND", "R604": "3V3", "R606": "3V3", "R608": "3V3", "R122": "GND", "R123": "3V3", "R116": "3V3",
         "C240": "GND", "R118": "GND", "C241": "GND", "R104": "GND", "C242": "GND", "R106": "GND", "C243": "GND",
         "R213": "3V3", "C239": "GND", "R301": "3V3", "C303": "GND"}


def plane_vias(pad, p):
    """Every shunt part of the grid: its 3V3 or GND pad (west end) to a via 0.75 mm further west."""
    for ref, net in SHUNT.items():
        n = "1" if ref.startswith("R") and net == "3V3" else "2"
        x, y = pad(ref, n)
        x2 = pad(ref, "2" if n == "1" else "1")[0]
        v = (x - 0.75, y) if x < x2 else (x + 0.75, y)
        p.track(net, "F.Cu", PWR, [(x, y), v])
        p.via(net, *v, *(V33 if net == "3V3" else GVIA))
    # R215 (TP_GPIO36 pull-up): pad 1 north to a 3V3 via
    x, y = pad("R215", 1)
    p.track("3V3", "F.Cu", PWR, [(x, y), (x, y - 0.75)])
    p.via("3V3", x, y - 0.75, *V33)


def flash_parts(pad, p):
    """R212 (CS pull-up) and TP202 west of the flash: VDD_FLASH by a via and B.Cu from pin 8's via."""
    a, b = pad("R212", 1), pad("R212", 2)
    p.track("/p4-core/FLASH_CS_F", "F.Cu", SIG, [b, (pad("U3", 1)[0] - 0.6, b[1])])
    v = (a[0], a[1] - 0.75)
    p.track("VDD_FLASH", "F.Cu", PWR, [a, v])
    p.via("VDD_FLASH", *v, *V33)
    v8 = pad("U3", 8)
    vv = (v8[0] + 1.25, v8[1])
    p.track("VDD_FLASH", "B.Cu", PWR, [v, (vv[0] - (vv[1] - v[1]), v[1]), vv])
    t = pad("TP202", 1)
    p.track("VDD_FLASH", "F.Cu", PWR, [v, (t[0] + 0.6, v[1]), (t[0], v[1] + 0.6), t])
    # TP203 (VDD_PSRAM) on C221's pad 1
    c, t = pad("C221", 1), pad("TP203", 1)
    p.track("VDD_PSRAM", "F.Cu", PWR, [c, (t[0] - 1.1, c[1]), (t[0] - 0.4, t[1] - 0.3), t])


def routed(p):
    """The connections drawn by the p4 group's grid router (out/critdev/p4/maze2.py, negotiated congestion on the
    harness board without these routes); ROUTED is its output, by job name."""
    for name, r in ROUTED.items():
        for net, layer, width, pts in r.get("tracks", []):
            p.track(net, layer, width, pts)
        for net, x, y in r.get("vias", []):
            p.via(net, x, y, *SV)


ROUTED = {
    # refclk: since 2026-12-13 (six layers) its long run lies on the inner signal layer (critical.INNER, W50_IN), on
    # the way it had on B.Cu: there it crossed from the 3V3 area of the supply plane to the VDD_HP area
    "refclk": {"tracks": [('/ETH_REFCLK_ALT', 'F.Cu', 0.1509, [(40.1, 25.525), (39.875, 25.525), (39.8, 25.6), (38.6, 25.6), (38.3, 25.9), (38.3, 26.8), (38.35, 26.85), (38.35, 26.9)]), ('/ETH_REFCLK_ALT', 'In2.Cu', 0.1349, [(38.35, 26.9), (39.05, 26.2), (40.9, 26.2), (41.3, 25.8), (41.3, 20.55), (44.05, 17.8), (48.55, 17.8), (48.9, 17.45), (53.7, 17.45), (54.55, 18.3), (54.55, 22.1)]), ('/ETH_REFCLK_ALT', 'F.Cu', 0.1509, [(54.55, 22.1), (54.85, 22.4)])],
             "vias": [('/ETH_REFCLK_ALT', 38.35, 26.9), ('/ETH_REFCLK_ALT', 54.55, 22.1)]},
    "tp26": {"tracks": [('/p4-core/TP_GPIO26', 'B.Cu', 0.1, [(50.5, 25.25), (50.5, 32.6), (50.6, 32.7)]), ('/p4-core/TP_GPIO26', 'F.Cu', 0.1, [(50.6, 32.7), (50.2, 33.1)])],
             "vias": [('/p4-core/TP_GPIO26', 50.6, 32.7)]},
    "tp27": {"tracks": [('/p4-core/TP_GPIO27', 'B.Cu', 0.1, [(49.2, 25), (49.5, 25.3), (49.5, 34.9)]), ('/p4-core/TP_GPIO27', 'F.Cu', 0.1, [(49.5, 34.9), (49.85, 35.25)])],
             "vias": [('/p4-core/TP_GPIO27', 49.5, 34.9)]},
    "rxd": {"tracks": [('/p4-core/UART0_RXD', 'B.Cu', 0.1, [(49.2, 20.1), (49.9, 20.8), (49.9, 45.9)]), ('/p4-core/UART0_RXD', 'F.Cu', 0.1, [(49.9, 45.9), (49.9, 46.25)])],
             "vias": [('/p4-core/UART0_RXD', 49.9, 45.9)]},
    "tp36": {"tracks": [('/p4-core/TP_GPIO36', 'B.Cu', 0.1, [(49.2, 20.8), (49.5, 21.1), (49.5, 22.8), (48.8, 23.5), (48.8, 32.7), (49.1, 33)]), ('/p4-core/TP_GPIO36', 'F.Cu', 0.1, [(49.1, 33), (49.1, 41.1), (49.85, 41.85)])],
             "vias": [('/p4-core/TP_GPIO36', 49.1, 33)]},
    "txd": {"tracks": [('/p4-core/UART0_TXD', 'B.Cu', 0.1, [V69, (50.3, 20.42), (50.2, 20.52), (50.2, 43.6), (50.3, 43.7)]), ('/p4-core/UART0_TXD', 'F.Cu', 0.1, [(50.3, 43.7), (50.15, 43.85), (50.15, 44.05)])],
             "vias": [('/p4-core/UART0_TXD', 50.3, 43.7)]},
    "tp33": {"tracks": [('/p4-core/TP_GPIO33', 'B.Cu', 0.1, [(49.1, 22.2), (49.1, 22.85), (48.55, 23.4), (48.55, 34.6), (49.5, 35.55), (49.5, 39.3)]), ('/p4-core/TP_GPIO33', 'F.Cu', 0.1, [(49.5, 39.3), (49.85, 39.65)])],
             "vias": [('/p4-core/TP_GPIO33', 49.5, 39.3)]},
    "tp32": {"tracks": [('/p4-core/TP_GPIO32', 'B.Cu', 0.1, [(50.55, 22.45), (50.55, 24.45), (51.5, 25.4), (51.5, 36.1)]), ('/p4-core/TP_GPIO32', 'F.Cu', 0.1, [(51.5, 36.1), (50.15, 37.45)])],
             "vias": [('/p4-core/TP_GPIO32', 51.5, 36.1)]},
    "tp36r": {"tracks": [('/p4-core/TP_GPIO36', 'F.Cu', 0.1, [(49.85, 41.85), (50.6, 42.6), (51.65, 42.6)])],
             "vias": []},
    "vddo4": {"tracks": [('/p4-core/VDDO_4', 'B.Cu', 0.15, [(53.7, 18.95), (53.7, 22.05), (56.45, 24.8), (56.45, 29.8)]), ('/p4-core/VDDO_4', 'F.Cu', 0.15, [(56.45, 29.8), (57, 30.35)])],
             "vias": [('/p4-core/VDDO_4', 56.45, 29.8)]},
    "c5boot": {"tracks": [('/C5_BOOT', 'B.Cu', 0.1, [V88, (46.025, 7.6), (37.6, 7.6), (30.95, 14.25), (24.35, 14.25), (12.85, 25.75)]), ('/C5_BOOT', 'F.Cu', 0.1, [(12.85, 25.75), (12.55, 25.75)])],
             "vias": [('/C5_BOOT', 12.85, 25.75)]},
    "c207": {"tracks": [('VDD_HP', 'B.Cu', 0.2, [(34.25, 25.95), (36.9, 25.95), (36.95, 25.9), (40.6, 25.9), (40.85, 25.65)])],
             "vias": []},
    "gpio530": {"tracks": [('/p4-core/TP_GPIO53', 'B.Cu', 0.1, [(42.9, 17.3), (42.6, 17), (39.05, 17), (36.2, 14.15)]), ('/p4-core/TP_GPIO53', 'F.Cu', 0.1, [(36.2, 14.15), (36.1, 14.05), (36.1, 10.6), (36.6, 10.1)])],
             "vias": [('/p4-core/TP_GPIO53', 36.2, 14.15)]},
    "c5en0": {"tracks": [('/C5_EN', 'B.Cu', 0.1, [(46.4, 17.3), (45.5, 16.4), (39.55, 16.4), (37.25, 14.1), (36.75, 14.1), (35.25, 12.6)]), ('/C5_EN', 'F.Cu', 0.1, [(35.25, 12.6), (34.9, 12.25)])],
             "vias": [('/C5_EN', 35.25, 12.6)]},
    "c5en1": {"tracks": [('/C5_EN', 'F.Cu', 0.1, [(35.15, 12.75), (33.65, 14.25), (33.65, 16.05)])],
             "vias": []},
    "c5en2": {"tracks": [('/C5_EN', 'F.Cu', 0.1, [(33.6, 15.8), (31.6, 15.8), (31.2, 16.2)])],
             "vias": []},
    "u0rxd0": {"tracks": [('/C5_U0RXD', 'B.Cu', 0.1, [(45.7, 17.3), (45.45, 17.05), (43.95, 17.05), (43.25, 17.75), (39.25, 17.75), (34.8, 13.3), (34.8, 10.95)]), ('/C5_U0RXD', 'F.Cu', 0.1, [(34.8, 10.95), (34.8, 10.1)])],
             "vias": [('/C5_U0RXD', 34.8, 10.95)]},
    "gpio540": {"tracks": [('/p4-core/TP_GPIO54', 'B.Cu', 0.1, [(42.6, 16.05), (42.5, 16.15), (40.25, 16.15), (38.1, 14), (38.1, 13.85), (36.9, 12.65)]), ('/p4-core/TP_GPIO54', 'F.Cu', 0.1, [(36.9, 12.65), (36.9, 12.3)])],
             "vias": [('/p4-core/TP_GPIO54', 36.9, 12.65)]},
    "wake0": {"tracks": [('/C5_WAKE', 'F.Cu', 0.1, [(40.6, 16.6), (40.15, 16.15), (36.6, 16.15)])],
             "vias": []},
    "wake1": {"tracks": [('/C5_WAKE', 'F.Cu', 0.1, [(36.55, 16.15), (35.75, 15.35), (34.45, 15.35)]), ('/C5_WAKE', 'B.Cu', 0.1, [(34.45, 15.35), (30.65, 15.35)]), ('/C5_WAKE', 'F.Cu', 0.1, [(30.65, 15.35), (30, 14.7)])],
             "vias": [('/C5_WAKE', 34.45, 15.35), ('/C5_WAKE', 30.65, 15.35)]},
    "p4en0": {"tracks": [('/P4_EN', 'F.Cu', 0.1, [(40.95, 16.6), (40.95, 16.25), (40.6, 15.9), (39.2, 15.9), (38.8, 15.5), (38.8, 13.6), (38.6, 13.4), (36.75, 13.4), (36.5, 13.15)]), ('/P4_EN', 'B.Cu', 0.1, [(36.5, 13.15), (35.7, 12.35)]), ('/P4_EN', 'F.Cu', 0.1, [(35.7, 12.35), (35.7, 12.75), (34.05, 14.4), (34.05, 16.75), (34, 16.8), (29, 16.8), (28.6, 16.4)])],
             "vias": [('/P4_EN', 36.5, 13.15), ('/P4_EN', 35.7, 12.35)]},
    "p4en1": {"tracks": [('/P4_EN', 'F.Cu', 0.1, [(30.95, 16.8), (30.95, 17.4)])],
             "vias": []},
    "p4en2": {"tracks": [('/P4_EN', 'F.Cu', 0.1, [(28.95, 16.8), (28.95, 16.95), (28.5, 17.4)])],
             "vias": []},
    "p4en3": {"tracks": [('/P4_EN', 'F.Cu', 0.1, [(28.6, 16.35), (28.6, 15.85), (27.6, 14.85)])],
             "vias": []},
    "w18_0": {"tracks": [('/VSYS_SENSE', 'F.Cu', 0.1, [(39.85, 23.05), (37.75, 23.05)]), ('/VSYS_SENSE', 'B.Cu', 0.1, [(37.75, 23.05), (34.4, 23.05), (33.05, 24.4), (31.45, 24.4)]), ('/VSYS_SENSE', 'F.Cu', 0.1, [(31.45, 24.4), (31.2, 24.4)])],
             "vias": [('/VSYS_SENSE', 37.75, 23.05), ('/VSYS_SENSE', 31.45, 24.4)]},
    "w18_1": {"tracks": [('/VSYS_SENSE', 'F.Cu', 0.1, [(31.15, 24.4), (30.75, 24), (29, 24), (28.6, 24.4)])],
             "vias": []},
    "w18_2": {"tracks": [('/VSYS_SENSE', 'F.Cu', 0.1, [(28.6, 24.4), (28.4, 24.4), (27.6, 25.2), (24.6, 25.2), (23.9, 25.9)])],
             "vias": []},
    "w16_0": {"tracks": [('/PWR_SRC_ST', 'F.Cu', 0.1, [(39.85, 22.35), (37.85, 22.35), (37.4, 21.9)]), ('/PWR_SRC_ST', 'B.Cu', 0.1, [(37.4, 21.9), (32.45, 21.9), (31.4, 22.95), (28.85, 22.95)]), ('/PWR_SRC_ST', 'F.Cu', 0.1, [(28.85, 22.95), (28.6, 23.2)])],
             "vias": [('/PWR_SRC_ST', 37.4, 21.9), ('/PWR_SRC_ST', 28.85, 22.95)]},
    "w20_0": {"tracks": [('/USBC_CC2_SENSE', 'F.Cu', 0.1, [(39.85, 23.75), (38.9, 23.75), (38.8, 23.65), (38.05, 23.65), (37.9, 23.8), (37.9, 24.55), (37.8, 24.65), (37.4, 24.65), (36.75, 25.3), (35.95, 25.3), (35.55, 25.7), (35.55, 26.55), (35.5, 26.6), (29, 26.6), (28.6, 26.2)])],
             "vias": []},
    "w20_1": {"tracks": [('/USBC_CC2_SENSE', 'F.Cu', 0.1, [(28.6, 26.25), (28.25, 26.6), (26.6, 26.6), (26.2, 26.2)])],
             "vias": []},
    "w6_0": {"tracks": [('/BUZZER_PWM', 'F.Cu', 0.1, [(39.85, 18.85), (39.7, 18.85), (39.5, 18.65), (37.9, 18.65)]), ('/BUZZER_PWM', 'B.Cu', 0.1, [(37.9, 18.65), (37.2, 17.95), (35.05, 17.95), (34.4, 18.6)]), ('/BUZZER_PWM', 'F.Cu', 0.1, [(34.4, 18.6), (31.6, 18.6), (31.2, 19)])],
             "vias": [('/BUZZER_PWM', 37.9, 18.65), ('/BUZZER_PWM', 34.4, 18.6)]},
    "w24_0": {"tracks": [('/p4-core/TP_GPIO22', 'F.Cu', 0.1, [(39.85, 25.2), (39.7, 25.2), (39.6, 25.3), (38.35, 25.3), (38.2, 25.45)]), ('/p4-core/TP_GPIO22', 'B.Cu', 0.1, [(38.2, 25.45), (38.55, 25.1), (39.25, 25.1), (39.55, 24.8), (39.55, 21.9), (37.85, 20.2), (37.25, 20.2), (37.15, 20.3), (35.1, 20.3), (34.95, 20.15), (22.55, 20.15)]), ('/p4-core/TP_GPIO22', 'F.Cu', 0.1, [(22.55, 20.15), (16.95, 25.75)])],
             "vias": [('/p4-core/TP_GPIO22', 38.2, 25.45), ('/p4-core/TP_GPIO22', 22.55, 20.15)]},
    "w19_0": {"tracks": [('/USBC_CC1_SENSE', 'F.Cu', 0.1, [(39.85, 23.4), (39.8, 23.35), (38.05, 23.35), (38, 23.4), (37.9, 23.4), (37.8, 23.5), (37.3, 23.5)]), ('/USBC_CC1_SENSE', 'B.Cu', 0.1, [(37.3, 23.5), (34.5, 23.5)]), ('/USBC_CC1_SENSE', 'F.Cu', 0.1, [(34.5, 23.5), (34.3, 23.5), (33.8, 24), (33.25, 24), (33.1, 24.15), (33.1, 25.45), (33.5, 25.85)])],
             "vias": [('/USBC_CC1_SENSE', 37.3, 23.5), ('/USBC_CC1_SENSE', 34.5, 23.5)]},
    "w19_1": {"tracks": [('/USBC_CC1_SENSE', 'F.Cu', 0.1, [(33.05, 25.45), (31.75, 25.45), (31.2, 26)])],
             "vias": []},
    "w17_0": {"tracks": [('/ACC_ID_ADC', 'F.Cu', 0.1, [(39.85, 22.7), (39.8, 22.65), (37.6, 22.65), (36.9, 23.35), (36.9, 23.75), (36.8, 23.75), (36.75, 23.8), (36.65, 23.8), (36.5, 23.95), (36.5, 24.25)])],
             "vias": []},
    "w17_1": {"tracks": [('/ACC_ID_ADC', 'F.Cu', 0.1, [(36.45, 23.95), (34.25, 23.95), (33.8, 24.4)])],
             "vias": []},
    "w13_0": {"tracks": [('/ACC_INT_N', 'F.Cu', 0.1, [(39.9, 21.3), (37.45, 21.3), (36.9, 21.85), (36.9, 22.75), (36.6, 23.05)])],
             "vias": []},
    "w13_1": {"tracks": [('/ACC_INT_N', 'F.Cu', 0.1, [(36.2, 23.05), (35.75, 22.6), (35.05, 22.6), (34.25, 21.8), (34.25, 21.55)]), ('/ACC_INT_N', 'B.Cu', 0.1, [(34.25, 21.55), (29, 21.55), (28.85, 21.7)]), ('/ACC_INT_N', 'F.Cu', 0.1, [(28.85, 21.7), (28.6, 21.7)])],
             "vias": [('/ACC_INT_N', 34.25, 21.55), ('/ACC_INT_N', 28.85, 21.7)]},
    "w12_0": {"tracks": [('/ACC_IO2', 'F.Cu', 0.1, [(39.85, 21), (39.8, 21.05), (39.15, 21.05), (39.1, 21), (37.45, 21), (36.55, 20.1), (36.55, 20.05), (36.45, 19.95), (35.35, 19.95), (33.6, 21.7)])],
             "vias": []},
    "w12_1": {"tracks": [('/ACC_IO2', 'F.Cu', 0.1, [(33.55, 21.7), (33.3, 21.45), (31.6, 21.45), (31.2, 21.85)])],
             "vias": []},
    "w11_0": {"tracks": [('/ACC_IO1', 'F.Cu', 0.1, [(39.85, 20.65), (39.75, 20.65), (39.6, 20.8), (39.25, 20.8), (39.2, 20.75), (37.75, 20.75), (37.6, 20.6)]), ('/ACC_IO1', 'B.Cu', 0.1, [(37.6, 20.6), (37.35, 20.85), (28.85, 20.85)]), ('/ACC_IO1', 'F.Cu', 0.1, [(28.85, 20.85), (28.6, 20.6)])],
             "vias": [('/ACC_IO1', 37.6, 20.6), ('/ACC_IO1', 28.85, 20.85)]},
    "w11_1": {"tracks": [('/ACC_IO1', 'B.Cu', 0.1, [(36.4, 20.85), (36.4, 21.45)]), ('/ACC_IO1', 'F.Cu', 0.1, [(36.4, 21.45), (36.4, 21.7)])],
             "vias": [('/ACC_IO1', 36.4, 21.45)]},
    "w15_0": {"tracks": [('/ACC_PWR_FLT_N', 'F.Cu', 0.1, [(39.85, 22.05), (38.3, 22.05), (38.15, 21.9), (37.95, 21.9)]), ('/ACC_PWR_FLT_N', 'B.Cu', 0.1, [(37.95, 21.9), (37.55, 22.3), (37.3, 22.3), (37.25, 22.25), (32.65, 22.25), (32.05, 22.85)]), ('/ACC_PWR_FLT_N', 'F.Cu', 0.1, [(32.05, 22.85), (31.6, 22.85), (31.2, 23.25)])],
             "vias": [('/ACC_PWR_FLT_N', 37.95, 21.9), ('/ACC_PWR_FLT_N', 32.05, 22.85)]},
    "w14_0": {"tracks": [('/ACC_PWR_EN', 'F.Cu', 0.1, [(39.85, 21.65), (38.75, 21.65)]), ('/ACC_PWR_EN', 'B.Cu', 0.1, [(38.75, 21.65), (37.85, 22.55), (34.35, 22.55), (34.05, 22.85)]), ('/ACC_PWR_EN', 'F.Cu', 0.1, [(34.05, 22.85), (33.8, 23.1)])],
             "vias": [('/ACC_PWR_EN', 38.75, 21.65), ('/ACC_PWR_EN', 34.05, 22.85)]},
    "w10_0": {"tracks": [('/SERVICE_BTN_N', 'F.Cu', 0.1, [(39.85, 20.3), (39.45, 20.3), (39.35, 20.4)]), ('/SERVICE_BTN_N', 'B.Cu', 0.1, [(39.35, 20.4), (39.1, 20.4), (37.3, 18.6), (36.5, 18.6), (36.4, 18.7), (35.2, 18.7), (35.1, 18.6)]), ('/SERVICE_BTN_N', 'F.Cu', 0.1, [(35.1, 18.6), (33.7, 20), (33.7, 20.25)])],
             "vias": [('/SERVICE_BTN_N', 39.35, 20.4), ('/SERVICE_BTN_N', 35.1, 18.6)]},
    "w10_1": {"tracks": [('/SERVICE_BTN_N', 'F.Cu', 0.1, [(33.7, 20), (31.6, 20), (31.2, 20.4)])],
             "vias": []},
    "w3_0": {"tracks": [('/LCD_RST_N', 'F.Cu', 0.1, [(39.85, 17.8), (39.7, 17.8), (39.6, 17.7), (39.3, 17.7), (39.05, 17.45), (36.6, 17.45)])],
             "vias": []},
    "w22_0": {"tracks": [('/p4-core/TP_GPIO20', 'F.Cu', 0.1, [(39.85, 24.5), (39.3, 24.5), (39.15, 24.65)]), ('/p4-core/TP_GPIO20', 'B.Cu', 0.1, [(39.15, 24.65), (35.7, 24.65), (35.4, 24.95), (22.15, 24.95)]), ('/p4-core/TP_GPIO20', 'F.Cu', 0.1, [(22.15, 24.95), (21.35, 25.75)])],
             "vias": [('/p4-core/TP_GPIO20', 39.15, 24.65), ('/p4-core/TP_GPIO20', 22.15, 24.95)]},
    "w23_0": {"tracks": [('/p4-core/TP_GPIO21', 'F.Cu', 0.1, [(39.85, 24.8), (39.55, 24.8), (39.3, 25.05), (37.9, 25.05), (37.55, 25.4)]), ('/p4-core/TP_GPIO21', 'B.Cu', 0.1, [(37.55, 25.4), (19.5, 25.4)]), ('/p4-core/TP_GPIO21', 'F.Cu', 0.1, [(19.5, 25.4), (19.15, 25.75)])],
             "vias": [('/p4-core/TP_GPIO21', 37.55, 25.4), ('/p4-core/TP_GPIO21', 19.5, 25.4)]},
    "w2_0": {"tracks": [('/LCD_BL_PWM', 'F.Cu', 0.1, [(39.85, 17.45), (39.6, 17.45), (39.3, 17.15), (34.05, 17.15), (33.8, 17.4)])],
             "vias": []},
    "w1_0": {"tracks": [('/p4-core/TP_GPIO1', 'F.Cu', 0.1, [(39.85, 17.1), (39.55, 16.8), (34.4, 16.8)]), ('/p4-core/TP_GPIO1', 'B.Cu', 0.1, [(34.4, 16.8), (23.45, 16.8), (14.8, 25.45)]), ('/p4-core/TP_GPIO1', 'F.Cu', 0.1, [(14.8, 25.45), (14.45, 25.85)])],
             "vias": [('/p4-core/TP_GPIO1', 34.4, 16.8), ('/p4-core/TP_GPIO1', 14.8, 25.45)]},
}


def fanout_twins(pad, p):
    """Vias that tools/pcb.py plan_fanout puts in any case, drawn here at the same spots (apply_fanout and
    Plan.apply skip a via that is already there) so that this group's routes are checked against them:
    the exposed pad's nine GND vias, and the VDD_HP vias of pins 54 (corner) and 76 just inside the pad row."""
    for dx in (-2.7, 0.0, 2.7):
        for dy in (-2.7, 0.0, 2.7):
            p.via("GND", 45.0 + dx, 21.5 + dy, 0.4, 0.2)
    p.track("VDD_HP", "F.Cu", 0.1, [pad("U1", 54), (49.15, 25.65)])
    p.via("VDD_HP", 49.15, 25.65, 0.4, 0.2)
    p.track("VDD_HP", "F.Cu", 0.2, [pad("U1", 76), (49.1, pad("U1", 76)[1])])
    p.via("VDD_HP", 49.1, pad("U1", 76)[1], 0.4, 0.2)


def build(pad):
    p = route.Plan()
    fanout_twins(pad, p)
    # ETH_REFCLK_ALT: a GND via within 1.0 mm of each of its two vias (Espressif's ground return at layer changes)
    p.via("GND", 38.95, 26.95, *GVIA)       # 0.65 mm from (38.3, 26.95), between C208 and the flash CS line
    p.via("GND", 54.95, 21.8, *GVIA)        # 0.57 mm from (54.5, 22.15) at R508
    routed(p)
    plane_vias(pad, p)
    flash_parts(pad, p)
    west(pad, p)
    east(pad, p)
    southeast(pad, p)
    south_mipi(pad, p)
    flash(pad, p)
    west_hp(pad, p)
    psram_caps(pad, p)
    north(pad, p)
    return p
