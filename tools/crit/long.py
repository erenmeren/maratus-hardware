"""Group long: the long, slow lines from the P4 and its parts to the far ends of the board, drawn before the
autorouter runs because it left 9 to 14 of them open (2026-11-30), and the PHY's 25 MHz crystal. Slow signals and
DC lines: no impedance, no length rule; 0.1 mm tracks, 0.2 mm for supplies, 0.4/0.2 mm vias.

The routes were found by a grid router (out/critdev/long/lmaze.py, after the p4 group's maze2.py: negotiated
congestion) on the placed board of all other groups, and are stored here as a fixed table: nothing is computed when
the placer runs. Rules kept by the router: 0.09 mm to foreign signal copper, 0.1 mm to GND / 3V3 and to the
impedance classes, 0.5 mm to the board edge, 3 mm round the screw holes, no track or via in critical.NO_B / NO_F,
no via under the P4 or in the supply plane's areas of other nets, vias 0.3 mm (edge) from the fast tracks, F.Cu and B.Cu
only. Closer than 0.3 mm beside a fast track (DSI, USB, SDIO, Ethernet pairs, RMII clock) and crossings of one on
the other layer at 45 degrees cost more; parallel to one on the other layer is not allowed.

PLACE holds the crystal's parts and every part a route ends on or passes near, at its place on the placed board,
so that the placer leaves it there.

Edited by hand on 2026-12-02, when SDIO moved to slot 1 and its six lines to F.Cu (tools/crit/north.py): C5_U0TXD and
C5_U0RXD cross the SDIO staircase at the module on B.Cu and hop over SUP_RESET_N on F.Cu between SDIO D0 and D1
(vias at x 30.05 and 30.85, y 10.86 and 11.37; the CLK/D0 gap carries the clock's guard since the same day); SUP_RESET_N leaves U10 through a via south of its pin 2 and runs down at x 30.45.

Edited by hand on 2026-12-12, for the Startek panel (tools/sheets/display.py): the Newhaven panel's lines and parts
(R401 to R403, R405 to R408, TP401, C401, the touch lines, LCD_RST_N, LCD_TE, LED_K#0/#2, LED_A#0) went, and so did
the mux's R108, R113, R114, R126 and their routes (MUX_OV2, MUX_PR1, PWR_SRC_ST to R126, VBUS#1 to R113), which
stood where J2's supply parts go now (the panel's lines are the lcd group since, tools/crit/lcd.py). R108, R113 and
R114 stand where the placer put them east of D0 and the autorouter joins them. In the first routing R126 (placed by
the placer in the DSI corridor north of J2) and R125 (east of D0, 9 mm from MUX_CP2) stayed open, so both are placed
here: R126 beside R108, pad 1 to a via and a B.Cu stub onto the status line's diagonal, pad 2 round R108's ground pad
to MUX_PR1, and R108's MUX_PR1 pad to a via and on B.Cu to MUX_PR1#0 (#r126, #r108); R125 at MUX_CP2#0's F.Cu piece
north of L101 (#r125). The status line PWR_SRC_ST#0 crossed J2's supply area on B.Cu on a diagonal 1.6 mm south-west
of ACC_PWR_EN and closed it off on that layer to the west, where the panel's LED and TE lines cross under the clock
(tools/crit/lcd.py): since 2026-12-12 it runs beside ACC_PWR_EN (0.32 mm, x - y = -3.65) from (35.6, 39.25) to
(42.6, 46.25) and down x = 42.6 to its old diagonal.

Edited by hand on 2026-12-12 for the single rear contacts (design-spec section 7): P1's rows moved from 2.4 to 3.0 mm
apart and its pads from 2.1 to 1.8 mm, so the routes that ended inside the old pads of b4 to b7 got 0.3 to 0.6 mm more
to the new pads' centres, and ACC_INT_N_PAD's run over a8 (row A 0.3 mm higher) goes along y 63.1 to x 30.4 and
turns down there; SERVICE_BTN_N's route to the service switch at the bottom edge went: the switch is the user
key on the back at the top right since (tools/pcb.py FIXED), and Freerouting did not find the way there in two
sessions, so /SERVICE_BTN_N#0 runs again by grid router (tools/gridroute/long/lmaze.py with the five screw holes, on
the board placed without it), from the B.Cu fan-out of the p4 group north and then west along y 2.1 to D703, the ESD
diode beside the key (since the same night at the top left seen from the front, the owner's corner; since 2026-12-13
the key sits on a tab of the board and D703 right of the tab): 4 vias, two
short F.Cu hops, none under the C5 module (its courtyard kept free of F.Cu and vias); D703 to SW701 is left to
Freerouting.

Edited on 2026-12-13 for bottom option A (USB-C in the middle, P1 4.5 mm higher, the mux in the bottom right; design-spec
section 12): every route with a point below y 52 went, and so did the ones to the mux's divider parts (now in
tools/crit/power.py). Freerouting left 9 lines open after two sessions (CC1_SENSE, PWR_SRC_ST, the accessory lines
from the P4's west grid to D602 and P1, VBUS to R109 and R113). 18 routes for them and their neighbours were drawn by
the grid router (tools/gridroute/long/lmaze.py, 30 passes, then ACC_INT_N_PAD#1 and ACC_ID#2 again with the other 16
fixed) on the board placed without them, and added with their ends and parts (names ending in "b"); D602, R601,
R703, R705, C302 and C701 stay where the placer had put them."""
import math

import route


# The PHY's 25 MHz crystal (tools/sheets/ethernet.py: Y2 between PHY_XI and PHY_XO, R503 0R X1-XI, R504 0R X2-XO,
# C507 / C508 20 pF load capacitors, R505 10M not fitted; IP101G data sheet docs/reference/
# IP101G_preliminary_datasheet_lcsc.pdf, PDF page 18 (IP101GR pin table): pin 2 X1, pin 3 X2; p.55 layout guideline:
# no signal parallel to the clock lines; p.57 table 13: 25 MHz, 20 pF load). Placed by hand on the PHY's north face,
# next to pins 2 and 3; all on
# F.Cu without a via; the load capacitors and the crystal's ground pads each have their own GND via.
XTAL_PLACE = {"Y2": (63.1, 13.6, 180), "R503": (63.2, 17.7, 90), "R504": (62.0, 17.7, 90), "R505": (62.6, 16.1, 180),
              "C507": (66.3, 12.75, 0), "C508": (60.35, 14.8, 270)}
XW = 0.15           # crystal lines
XTAL_PADS = {("Y2", "1"): (64.2, 12.75), ("Y2", "3"): (62.0, 14.45), ("Y2", "2"): (62.0, 12.75), ("Y2", "4"): (64.2, 14.45),
             ("R503", "1"): (63.2, 18.21), ("R503", "2"): (63.2, 17.19), ("R504", "1"): (62.0, 18.21),
             ("R504", "2"): (62.0, 17.19), ("R505", "1"): (63.11, 16.1), ("R505", "2"): (62.09, 16.1),
             ("C507", "1"): (65.82, 12.75), ("C507", "2"): (66.78, 12.75), ("C508", "1"): (60.35, 14.32),
             ("C508", "2"): (60.35, 15.28), ("U7", "2"): (62.5, 20.05), ("U7", "3"): (62.1, 20.05)}
XTAL_TRACKS = [
    ("/ethernet/PHY_X2", XW, [(62.1, 20.05), (62.1, 18.21)]),                                   # pin 3 to R504
    ("/ethernet/PHY_X1", XW, [(62.5, 20.05), (62.5, 19.1), (63.2, 18.4), (63.2, 18.21)]),       # pin 2 to R503
    ("/ethernet/PHY_XO", XW, [(62.0, 17.19), (62.0, 14.45)]),                                   # R504, R505 pad 2, Y2 pad 3
    ("/ethernet/PHY_XO", XW, [(60.35, 14.32), (61.6, 14.32)]),                                  # C508
    ("/ethernet/PHY_XI", XW, [(63.2, 17.19), (63.2, 16.9), (63.1, 16.8), (63.1, 13.9), (63.65, 13.35), (64.2, 12.75)]),
    ("/ethernet/PHY_XI", XW, [(64.2, 12.75), (65.82, 12.75)]),                                  # C507
]
XTAL_GND = [((66.78, 12.75), (67.45, 12.75)), ((60.35, 15.28), (60.6, 15.95)),                  # C507, C508
            ((62.0, 12.75), (62.0, 11.4)), ((64.2, 14.45), (65.6, 14.45))]                      # Y2 pads 2 and 4
# Router keep-outs round the crystal: B.Cu (rule area) only where no other group has copper on B.Cu (the eth group's
# MDIO and reset lines cross under R503 / R504 at y 16.45 and 16.95), F.Cu over the crystal, its parts and lines.
NO_B = [(61.1, 11.65, 65.3, 16.2)]  # the eth group's reset via at (61.4, 16.45) stays outside
NO_F = [(61.1, 11.65, 65.3, 15.4), (61.65, 15.4, 63.75, 19.1)]


def xtal(pad, p):
    off = [k for k, xy in XTAL_PADS.items() if math.dist(pad(*k), xy) > 1e-3]
    assert not off, f"long: crystal pads not where its lines were drawn: {[(k, pad(*k)) for k in off]}"
    for net, w, pts in XTAL_TRACKS:
        p.track(net, "F.Cu", w, pts)
    for a, v in XTAL_GND:
        p.track("GND", "F.Cu", 0.3, [a, v])
        p.via("GND", *v, 0.4, 0.2)

PLACE = dict(XTAL_PLACE)
PLACE.update({
    "C105": (45.75, 41.9, 90),
    "C106": (51.6, 49.65, 90),
    "C301": (15.75, 28.4, 180),
    "C404": (27.25, 41.9, 90),
    "C405": (24.05, 42, 180),
    "C501": (61.7, 27.65, 0),
    "C502": (67.4, 19.95, 0),
    "C503": (57.65, 15.2, 180),
    "C504": (65.95, 16.9, 0),
    "C505": (66.1, 27.8, 0),
    "C506": (69.3, 22.55, 270),
    "D401": (24.1, 47.5, 180),
    "D601": (32.45, 37.15, 90),
    "L401": (19.15, 41.2, 0),
    "R121": (56.5, 39.85, 180),
    "R315": (27.8, 2.85, 270),
    "R316": (19.55, 31.85, 270),
    "R409": (28.2, 38.7, 180),
    "R410": (26.55, 50.7, 270),
    "R501": (61.95, 29.4, 180),
    "R514": (68.65, 17, 270),
    "R515": (64.3, 30.15, 90),
    "R516": (59.8, 30.95, 90),
    "R517": (62, 31.15, 180),
    "R518": (67.85, 14.75, 0),
    "R519": (66.1, 30.35, 270),
    "TP103": (56.5, 37.55, 0),
    "TP201": (39.7, 33.4, 0),
    "TP204": (55.05, 33.3, 0),
    "TP307": (16.5, 31.1, 0),
    "TP402": (24.4, 39.35, 0),
    "TP403": (28.9, 36.3, 0),
    "U10": (31.4, 2.9, 0),
    "C302": (21.2, 31.8, 270),
    "C701": (12.6, 59.6, 0),
    "D602": (33.05, 57.3, 270),
    "R601": (27.4, 65.05, 0),
    "R703": (9.75, 59.5, 270),
    "R705": (7.4, 59.9, 180),
})
ZONES = []
SV = (0.4, 0.2)     # via of these lines

# pads the routes end in, with the centre they were drawn to
ENDS = {
    ("C105", "1"): (45.75, 42.85),
    ("C106", "1"): (51.6, 50.13),
    ("C108", "1"): (55.65, 59.85),
    ("C211", "1"): (45.75, 29.095),
    ("C212", "1"): (45.75, 27.985),
    ("C213", "1"): (45.75, 31.34),
    ("C303", "1"): (30.98, 16.3),
    ("C404", "1"): (27.25, 42.85),
    ("C501", "1"): (61.22, 27.65),
    ("C502", "1"): (66.625, 19.95),
    ("C503", "1"): (58.13, 15.2),
    ("C504", "1"): (65.175, 16.9),
    ("C505", "1"): (65.325, 27.8),
    ("C506", "1"): (69.3, 22.07),
    ("C702", "1"): (30.98, 20.5),
    ("D703", "1"): (11.457, 1.0),
    ("D401", "1"): (25.75, 47.5),
    ("D601", "3"): (32.45, 36.2125),
    ("R116", "2"): (28.41, 23.3),
    ("R117", "1"): (22.69, 26.1),
    ("R121", "1"): (57.01, 39.85),
    ("R122", "1"): (33.61, 23.3),
    ("R123", "2"): (31.01, 23.3),
    ("R124", "1"): (27.39, 17.65),
    ("R315", "2"): (27.8, 3.36),
    ("R316", "1"): (19.55, 31.34),
    ("R317", "2"): (35.39, 16.3),
    ("R409", "1"): (29.025, 38.7),
    ("R410", "1"): (26.55, 50.19),
    ("R411", "1"): (33.61, 17.65),
    ("R501", "2"): (61.44, 29.4),
    ("R512", "1"): (63.55, 26.51),
    ("R514", "1"): (68.65, 16.49),
    ("R514", "2"): (68.65, 17.51),
    ("R515", "1"): (64.3, 30.66),
    ("R515", "2"): (64.3, 29.64),
    ("R516", "1"): (59.8, 31.46),
    ("R516", "2"): (59.8, 30.44),
    ("R517", "1"): (62.51, 31.15),
    ("R517", "2"): (61.49, 31.15),
    ("R518", "1"): (67.34, 14.75),
    ("R519", "1"): (66.1, 29.84),
    ("R602", "1"): (32.59, 24.5),
    ("R603", "2"): (35.39, 21.95),
    ("R605", "2"): (29.99, 21.95),
    ("R607", "2"): (35.39, 23.3),
    ("R704", "2"): (29.99, 19.1),
    ("TP201", "1"): (39.7, 33.4),
    ("TP303", "1"): (34.65, 9.75),
    ("TP304", "1"): (45.5, 8.3),
    ("TP402", "1"): (24.4, 39.35),
    ("TP403", "1"): (28.9, 36.3),
    ("U10", "2"): (30.4625, 3.85),
    ("U2", "15"): (7.6, 5.4),
    ("U2", "24"): (7.6, 16.83),
    ("U2", "25"): (7.6, 18.1),
    ("U2", "3"): (25.1, 19.37),
    ("U2", "4"): (25.1, 18.1),
    ("U2", "5"): (25.1, 16.83),
    ("U7", "1"): (62.9, 20.05),
    ("U7", "11"): (59.55, 21.4),
    ("U7", "12"): (59.55, 21.8),
    ("U7", "13"): (59.55, 22.2),
    ("U7", "20"): (61.3, 23.95),
    ("U7", "21"): (61.7, 23.95),
    ("U7", "28"): (63.45, 22.2),
    ("U7", "31"): (63.45, 21),
    ("U7", "4"): (61.7, 20.05),
    ("U8", "3"): (23.1625, 45.15),
    ("U8", "4"): (24.8375, 45.15),
    ("U9", "3"): (55.4625, 47.95),
    ("U9", "4"): (57.7375, 47.95),
    ("U9", "5"): (57.7375, 47),
    ("U9", "6"): (57.7375, 46.05),
    ("D602", "1"): (34.05, 56.915),
    ("D602", "2"): (33.55, 56.915),
    ("D602", "4"): (32.55, 56.915),
    ("D602", "5"): (32.05, 56.915),
    ("P1", "b4"): (41.5, 63),
    ("P1", "b5"): (38.5, 63),
    ("P1", "b6"): (35.5, 63),
    ("P1", "b7"): (32.5, 63),
    ("R103", "2"): (29.4, 66.11),
    ("R105", "2"): (43, 54.79),
    ("R109", "1"): (65.1, 66.01),
    ("R113", "1"): (67.2, 66.01),
    ("R126", "1"): (65.1, 61.89),
    ("R601", "2"): (27.91, 65.05),
    ("R703", "1"): (9.75, 58.99),
    ("R705", "1"): (7.91, 59.9),
}


def build(pad):
    off = [k for k, xy in ENDS.items() if math.dist(pad(*k), xy) > 1e-3]
    assert not off, f"long: pads moved under the routes: {off[:6]}"
    p = route.Plan()
    xtal(pad, p)
    for name, r in ROUTED.items():
        for net, layer, width, pts in r["tracks"]:
            p.track(net, layer, width, pts)
        for net, x, y in r["vias"]:
            p.via(net, x, y, *SV)
    return p


# job name (net#k: k-th missing connection of the net) -> tracks (net, layer, width, points) and vias (net, x, y)
ROUTED = {
    "/SERVICE_BTN_N#0": {"tracks": [('/SERVICE_BTN_N', 'B.Cu', 0.1, [(37.95, 19.2), (38.25, 18.9), (38.25, 17.6), (33.35, 12.7), (33, 12.7)]), ('/SERVICE_BTN_N', 'F.Cu', 0.1, [(33, 12.7), (32.8, 12.7), (32.4, 12.3)]), ('/SERVICE_BTN_N', 'B.Cu', 0.1, [(32.4, 12.3), (32.4, 11.85), (33.6, 10.65), (33.9, 10.65), (35.65, 8.9), (35.65, 8.75)]), ('/SERVICE_BTN_N', 'F.Cu', 0.1, [(35.65, 8.75), (35.15, 8.25)]), ('/SERVICE_BTN_N', 'B.Cu', 0.1, [(35.15, 8.25), (35.15, 8.15), (29.1, 2.1), (12.65, 2.1), (11.7, 1.15)])],
        "vias": [('/SERVICE_BTN_N', 33, 12.7), ('/SERVICE_BTN_N', 32.4, 12.3), ('/SERVICE_BTN_N', 35.65, 8.75), ('/SERVICE_BTN_N', 35.15, 8.25)]},
    "/ethernet/PHY_AD3#0": {"tracks": [('/ethernet/PHY_AD3', 'F.Cu', 0.1, [(65.85, 29.65), (65.4, 29.65)]), ('/ethernet/PHY_AD3', 'B.Cu', 0.1, [(65.4, 29.65), (64.2, 29.65), (60.2, 25.65), (56.85, 25.65)]), ('/ethernet/PHY_AD3', 'F.Cu', 0.1, [(56.85, 25.65), (55.2, 25.65)]), ('/ethernet/PHY_AD3', 'B.Cu', 0.1, [(55.2, 25.65), (53.05, 23.5), (53.05, 21.15), (53.3, 20.9)]), ('/ethernet/PHY_AD3', 'F.Cu', 0.1, [(53.3, 20.9), (54.4, 19.8), (54.7, 19.8), (54.7, 19.6), (55.15, 19.15)]), ('/ethernet/PHY_AD3', 'B.Cu', 0.1, [(55.15, 19.15), (55.65, 19.65), (55.65, 21.4)]), ('/ethernet/PHY_AD3', 'F.Cu', 0.1, [(55.65, 21.4), (55.85, 21.6), (56.1, 21.6), (56.3, 21.8), (56.5, 21.8), (56.55, 21.75), (57.15, 21.75), (57.2, 21.8), (58.45, 21.8), (58.5, 21.75), (58.6, 21.85), (59.1, 21.85), (59.15, 21.8), (59.25, 21.8)])],
        "vias": [('/ethernet/PHY_AD3', 65.4, 29.65), ('/ethernet/PHY_AD3', 56.85, 25.65), ('/ethernet/PHY_AD3', 55.2, 25.65), ('/ethernet/PHY_AD3', 53.3, 20.9), ('/ethernet/PHY_AD3', 55.15, 19.15), ('/ethernet/PHY_AD3', 55.65, 21.4)]},
    "/ethernet/PHY_AD0#0": {"tracks": [('/ethernet/PHY_AD0', 'F.Cu', 0.1, [(61.3, 30.9), (61.05, 30.9)]), ('/ethernet/PHY_AD0', 'B.Cu', 0.1, [(61.05, 30.9), (57, 30.9), (56.1, 30), (56.1, 25.05), (53.95, 22.9)]), ('/ethernet/PHY_AD0', 'F.Cu', 0.1, [(53.95, 22.9), (54.05, 22.8), (54.05, 21.95), (54.4, 21.6), (54.4, 21.5), (54.45, 21.5), (54.5, 21.45), (54.7, 21.45), (54.7, 21.4), (55.1, 21), (55.8, 21), (56.3, 21.5), (57.65, 21.5), (57.7, 21.55), (58.4, 21.55), (58.45, 21.5), (59.5, 21.5), (59.6, 21.4)])],
        "vias": [('/ethernet/PHY_AD0', 61.05, 30.9), ('/ethernet/PHY_AD0', 53.95, 22.9)]},
    "/ACC_PWR_FLT_N#0": {"tracks": [('/ACC_PWR_FLT_N', 'F.Cu', 0.1, [(31.2, 23.55), (31.8, 24.15), (31.8, 24.7), (30.95, 25.55), (25.65, 25.55), (25.55, 25.65), (25.55, 26.6), (25.65, 26.7)]), ('/ACC_PWR_FLT_N', 'B.Cu', 0.1, [(25.65, 26.7), (29, 26.7), (33.85, 31.55)]), ('/ACC_PWR_FLT_N', 'F.Cu', 0.1, [(33.85, 31.55), (33.35, 32.05), (33.2, 32.05)]), ('/ACC_PWR_FLT_N', 'B.Cu', 0.1, [(33.2, 32.05), (38.85, 37.7), (39.25, 37.7), (41.45, 39.9), (41.45, 40.3), (43, 41.85), (44.5, 41.85), (48.5, 45.85), (49.3, 45.85), (51, 47.55), (54.5, 47.55)]), ('/ACC_PWR_FLT_N', 'F.Cu', 0.1, [(54.5, 47.55), (54.55, 47.5), (56.9, 47.5), (57.15, 47.75)])],
        "vias": [('/ACC_PWR_FLT_N', 25.65, 26.7), ('/ACC_PWR_FLT_N', 33.85, 31.55), ('/ACC_PWR_FLT_N', 33.2, 32.05), ('/ACC_PWR_FLT_N', 54.5, 47.55)]},
    "/ACC_PWR_EN#0": {"tracks": [('/ACC_PWR_EN', 'F.Cu', 0.1, [(33.4, 23.05), (32.85, 22.5), (31.35, 22.5), (31.25, 22.6)]), ('/ACC_PWR_EN', 'B.Cu', 0.1, [(31.25, 22.6), (26.5, 22.6), (25.6, 23.5), (24.75, 23.5)]), ('/ACC_PWR_EN', 'F.Cu', 0.1, [(24.75, 23.5), (22.7, 25.55), (22.4, 25.55), (22.2, 25.75), (22.2, 27), (23.75, 28.55)]), ('/ACC_PWR_EN', 'B.Cu', 0.1, [(23.75, 28.55), (33.5, 38.3), (35.1, 38.3), (43, 46.2), (46.65, 46.2), (48.5, 48.05), (54.6, 48.05)]), ('/ACC_PWR_EN', 'F.Cu', 0.1, [(54.6, 48.05), (54.9, 48.05)])],
        "vias": [('/ACC_PWR_EN', 31.25, 22.6), ('/ACC_PWR_EN', 24.75, 23.5), ('/ACC_PWR_EN', 23.75, 28.55), ('/ACC_PWR_EN', 54.6, 48.05)]},
    "/ACC_ID_ADC#0": {"tracks": [('/ACC_ID_ADC', 'F.Cu', 0.1, [(34.05, 24.2), (34.05, 24.25)]), ('/ACC_ID_ADC', 'B.Cu', 0.1, [(34.05, 24.25), (33.55, 24.75), (30.15, 24.75), (29.5, 24.1), (26.55, 24.1), (26.5, 24.15), (26.45, 24.15), (26, 24.6), (24.2, 24.6)]), ('/ACC_ID_ADC', 'F.Cu', 0.1, [(24.2, 24.6), (23.2, 25.6), (23.2, 27.3), (24.25, 28.35), (24.25, 28.55)]), ('/ACC_ID_ADC', 'B.Cu', 0.1, [(24.25, 28.55), (25.25, 28.55), (32.05, 35.35)]), ('/ACC_ID_ADC', 'F.Cu', 0.1, [(32.05, 35.35), (32.25, 35.55)])],
        "vias": [('/ACC_ID_ADC', 34.05, 24.25), ('/ACC_ID_ADC', 24.2, 24.6), ('/ACC_ID_ADC', 24.25, 28.55), ('/ACC_ID_ADC', 32.05, 35.35)]},
    "/C5_U0TXD#0": {"tracks": [('/C5_U0TXD', 'F.Cu', 0.1, [(45.2, 8.05), (44.4, 7.25)]), ('/C5_U0TXD', 'B.Cu', 0.1, [(44.4, 7.25), (36.65, 7.25), (34.5, 9.4), (32.53, 11.37), (30.85, 11.37)]), ('/C5_U0TXD', 'F.Cu', 0.1, [(30.85, 11.37), (30.05, 11.37)]), ('/C5_U0TXD', 'B.Cu', 0.1, [(30.05, 11.37), (29.33, 10.65), (19.2, 10.65), (12.1, 17.75), (8.5, 17.75)]), ('/C5_U0TXD', 'F.Cu', 0.1, [(8.5, 17.75), (8.25, 17.75)])],
        "vias": [('/C5_U0TXD', 44.4, 7.25), ('/C5_U0TXD', 30.85, 11.37), ('/C5_U0TXD', 30.05, 11.37), ('/C5_U0TXD', 8.5, 17.75)]},
    "/LCD_BL_PWM#0": {"tracks": [('/LCD_BL_PWM', 'F.Cu', 0.1, [(33.4, 17.9), (33.2, 18.1)]), ('/LCD_BL_PWM', 'B.Cu', 0.1, [(33.2, 18.1), (23.3, 18.1), (18, 23.4), (17.55, 23.4), (16.3, 24.65), (16.3, 35.3), (16.7, 35.7)]), ('/LCD_BL_PWM', 'F.Cu', 0.1, [(16.7, 35.7), (19.35, 38.35)]), ('/LCD_BL_PWM', 'B.Cu', 0.1, [(19.35, 38.35), (24.4, 43.4), (24.4, 44.8)]), ('/LCD_BL_PWM', 'F.Cu', 0.1, [(24.4, 44.8), (24.4, 45.05)])],
        "vias": [('/LCD_BL_PWM', 33.2, 18.1), ('/LCD_BL_PWM', 16.7, 35.7), ('/LCD_BL_PWM', 19.35, 38.35), ('/LCD_BL_PWM', 24.4, 44.8)]},
    "5V_SYS#4": {"tracks": [('5V_SYS', 'F.Cu', 0.2, [(45.15, 42.5), (45.15, 42.4), (44.8, 42.05), (44.8, 39.45)]), ('5V_SYS', 'B.Cu', 0.2, [(44.8, 39.45), (44.15, 38.8), (43.55, 38.8), (43.35, 38.6), (43.35, 37.75), (42.15, 36.55), (41.8, 36.55), (37.6, 32.35)]), ('5V_SYS', 'F.Cu', 0.2, [(37.6, 32.35), (37.6, 31.55)]), ('5V_SYS', 'B.Cu', 0.2, [(37.6, 31.55), (35.35, 29.3), (33.15, 29.3), (29.5, 25.65), (23.8, 25.65), (22.85, 26.6)]), ('5V_SYS', 'F.Cu', 0.2, [(22.85, 26.6), (22.85, 26.3)])],
        "vias": [('5V_SYS', 44.8, 39.45), ('5V_SYS', 37.6, 32.35), ('5V_SYS', 37.6, 31.55), ('5V_SYS', 22.85, 26.6)]},
    "/C5_U0RXD#0": {"tracks": [('/C5_U0RXD', 'F.Cu', 0.1, [(34.65, 9.75), (34.15, 9.25), (34.15, 9.0)]), ('/C5_U0RXD', 'B.Cu', 0.1, [(34.15, 9.0), (32.29, 10.86), (30.85, 10.86)]), ('/C5_U0RXD', 'F.Cu', 0.1, [(30.85, 10.86), (30.05, 10.86)]), ('/C5_U0RXD', 'B.Cu', 0.1, [(30.05, 10.86), (29.44, 10.25), (19.2, 10.25), (13.2, 16.25), (8.7, 16.25), (8.5, 16.45)]), ('/C5_U0RXD', 'F.Cu', 0.1, [(8.5, 16.45), (8.25, 16.45)])],
        "vias": [('/C5_U0RXD', 34.15, 9.0), ('/C5_U0RXD', 30.85, 10.86), ('/C5_U0RXD', 30.05, 10.86), ('/C5_U0RXD', 8.5, 16.45)]},
    "/C5_BOOT#0": {"tracks": [('/C5_BOOT', 'B.Cu', 0.1, [(22.95, 15.6), (22.9, 15.55)]), ('/C5_BOOT', 'F.Cu', 0.1, [(22.9, 15.55), (18.15, 10.8)]), ('/C5_BOOT', 'B.Cu', 0.1, [(18.15, 10.8), (13.1, 5.75), (8.5, 5.75)]), ('/C5_BOOT', 'F.Cu', 0.1, [(8.5, 5.75), (8.25, 5.75)])],
        "vias": [('/C5_BOOT', 22.9, 15.55), ('/C5_BOOT', 18.15, 10.8), ('/C5_BOOT', 8.5, 5.75)]},
    "/wifi/C5_WAKE_C5#1": {"tracks": [('/wifi/C5_WAKE_C5', 'F.Cu', 0.1, [(24.45, 18.45), (23.6, 18.45), (17.2, 24.85)]), ('/wifi/C5_WAKE_C5', 'B.Cu', 0.1, [(17.2, 24.85), (16.65, 25.4), (16.65, 30.75)])],
        "vias": [('/wifi/C5_WAKE_C5', 17.2, 24.85), ('/wifi/C5_WAKE_C5', 16.65, 30.75)]},
    "/wifi/C5_STRAP_MTDI#0": {"tracks": [('/wifi/C5_STRAP_MTDI', 'F.Cu', 0.1, [(19.3, 31.15), (19, 31.15), (18, 30.15), (18, 27.9), (17.05, 26.95), (15.6, 26.95), (15.55, 26.9), (15.55, 23.85), (15.7, 23.7)]), ('/wifi/C5_STRAP_MTDI', 'B.Cu', 0.1, [(15.7, 23.7), (23.3, 16.1)]), ('/wifi/C5_STRAP_MTDI', 'F.Cu', 0.1, [(23.3, 16.1), (24.15, 16.1), (24.5, 16.45)])],
        "vias": [('/wifi/C5_STRAP_MTDI', 15.7, 23.7), ('/wifi/C5_STRAP_MTDI', 23.3, 16.1)]},
    "/power/SUP_RESET_N#0": {"tracks": [('/power/SUP_RESET_N', 'F.Cu', 0.1, [(27.6, 17.4), (27.85, 17.15), (27.85, 15.85), (27.6, 15.6), (27.1, 15.6), (26.4, 14.9), (26.4, 13.7)]), ('/power/SUP_RESET_N', 'B.Cu', 0.1, [(26.4, 13.7), (28.65, 13.7), (30.45, 11.9), (30.45, 4.5)]), ('/power/SUP_RESET_N', 'F.Cu', 0.1, [(30.45, 4.5), (30.45, 4.05)])],
        "vias": [('/power/SUP_RESET_N', 26.4, 13.7), ('/power/SUP_RESET_N', 30.45, 4.5)]},
    "/wifi/C5_STRAP_MTDI#1": {"tracks": [('/wifi/C5_STRAP_MTDI', 'F.Cu', 0.1, [(24.45, 16.45), (24.45, 16.35), (24.25, 16.15), (24.2, 16.15), (24.05, 16), (24.05, 9.9)]), ('/wifi/C5_STRAP_MTDI', 'B.Cu', 0.1, [(24.05, 9.9), (25.85, 8.1), (25.85, 7.15), (27.35, 5.65), (27.35, 3.75)]), ('/wifi/C5_STRAP_MTDI', 'F.Cu', 0.1, [(27.35, 3.75), (27.55, 3.55)])],
        "vias": [('/wifi/C5_STRAP_MTDI', 24.05, 9.9), ('/wifi/C5_STRAP_MTDI', 27.35, 3.75)]},
    "/wifi/C5_WAKE_C5#0": {"tracks": [('/wifi/C5_WAKE_C5', 'F.Cu', 0.1, [(35.2, 16.05), (35, 15.85)]), ('/wifi/C5_WAKE_C5', 'B.Cu', 0.1, [(35, 15.85), (30.45, 15.85), (30.05, 15.45), (25, 15.45), (24, 16.45)]), ('/wifi/C5_WAKE_C5', 'F.Cu', 0.1, [(24, 16.45), (23.8, 16.65), (23.8, 17.35), (24.2, 17.75), (24.45, 17.75)])],
        "vias": [('/wifi/C5_WAKE_C5', 35, 15.85), ('/wifi/C5_WAKE_C5', 24, 16.45)]},
    "VDD_MIPI#4": {"tracks": [('VDD_MIPI', 'F.Cu', 0.2, [(45.7, 31.5), (45.7, 36.85)]), ('VDD_MIPI', 'B.Cu', 0.2, [(45.7, 36.85), (47.8, 38.95), (47.8, 41.55), (48.45, 42.2), (48.85, 42.2), (49.5, 42.85)]), ('VDD_MIPI', 'F.Cu', 0.2, [(49.5, 42.85), (49.6, 42.95), (50.75, 42.95)]), ('VDD_MIPI', 'B.Cu', 0.2, [(50.75, 42.95), (50.75, 42.25), (51, 42)]), ('VDD_MIPI', 'F.Cu', 0.2, [(51, 42), (51.25, 41.75), (51.25, 41.25)]), ('VDD_MIPI', 'B.Cu', 0.2, [(51.25, 41.25), (51.25, 37.7), (52.95, 36), (53.35, 36), (54.9, 34.45), (54.9, 33.6)])],
        "vias": [('VDD_MIPI', 45.7, 36.85), ('VDD_MIPI', 49.5, 42.85), ('VDD_MIPI', 50.75, 42.95), ('VDD_MIPI', 51, 42), ('VDD_MIPI', 51.25, 41.25), ('VDD_MIPI', 54.9, 33.6)]},
    "5V_SYS#2": {"tracks": [('5V_SYS', 'B.Cu', 0.2, [(54.15, 45.35), (53.35, 46.15), (52.65, 46.15), (52.45, 46.35), (51.15, 46.35), (50.25, 45.45)]), ('5V_SYS', 'F.Cu', 0.2, [(50.25, 45.45), (49.55, 45.45)]), ('5V_SYS', 'B.Cu', 0.2, [(49.55, 45.45), (49.55, 45.3), (48.85, 44.6), (48.45, 44.6), (47.05, 43.2), (46.65, 43.2)]), ('5V_SYS', 'F.Cu', 0.2, [(46.65, 43.2), (46.35, 43.2)])],
        "vias": [('5V_SYS', 50.25, 45.45), ('5V_SYS', 49.55, 45.45), ('5V_SYS', 46.65, 43.2)]},
    "V_ACC#1": {"tracks": [('V_ACC', 'F.Cu', 0.2, [(57.2, 45.9), (57.2, 45.55)]), ('V_ACC', 'B.Cu', 0.2, [(57.2, 45.55), (56.65, 45), (56.65, 37.85)])],
        "vias": [('V_ACC', 57.2, 45.55), ('V_ACC', 56.65, 37.85)]},
    "/ethernet/PHY_COL#0": {"tracks": [('/ethernet/PHY_COL', 'F.Cu', 0.1, [(68.4, 17.7), (68.2, 17.9), (65.55, 17.9), (65.5, 17.95), (64.3, 17.95), (64.15, 18.1), (64.15, 18.15), (63.85, 18.45), (63.85, 19.15), (63.55, 19.45), (63.5, 19.45)]), ('/ethernet/PHY_COL', 'B.Cu', 0.1, [(63.5, 19.45), (61.7, 19.45)]), ('/ethernet/PHY_COL', 'F.Cu', 0.1, [(61.7, 19.45), (61.7, 19.75)])],
        "vias": [('/ethernet/PHY_COL', 63.5, 19.45), ('/ethernet/PHY_COL', 61.7, 19.45)]},
    "/power/ACC_ILIM#0": {"tracks": [('/power/ACC_ILIM', 'F.Cu', 0.1, [(57.2, 40.1), (57.45, 40.1)]), ('/power/ACC_ILIM', 'B.Cu', 0.1, [(57.45, 40.1), (57.05, 40.5), (57.05, 44.8)]), ('/power/ACC_ILIM', 'F.Cu', 0.1, [(57.05, 44.8), (56.85, 45), (56.85, 46.5), (57.15, 46.8)])],
        "vias": [('/power/ACC_ILIM', 57.45, 40.1), ('/power/ACC_ILIM', 57.05, 44.8)]},
    "VDD_HP#0": {"tracks": [('VDD_HP', 'B.Cu', 0.2, [(37.85, 25.95), (37.85, 27.05), (37.9, 27.05), (37.95, 27.1), (37.95, 27.15), (38, 27.15), (38, 27.2), (38.05, 27.2), (38.05, 27.25), (38.1, 27.25), (38.1, 27.3), (38.15, 27.3), (38.55, 27.7), (38.65, 27.7)]), ('VDD_HP', 'F.Cu', 0.2, [(38.65, 27.7), (38.5, 27.85), (37.8, 27.85)]), ('VDD_HP', 'B.Cu', 0.2, [(37.8, 27.85), (37.8, 29.65), (39.7, 31.55)]), ('VDD_HP', 'F.Cu', 0.2, [(39.7, 31.55), (39.7, 33.05)])],
        "vias": [('VDD_HP', 38.65, 27.7), ('VDD_HP', 37.8, 27.85), ('VDD_HP', 39.7, 31.55)]},
    "/ethernet/PHY_TXER#0": {"tracks": [('/ethernet/PHY_TXER', 'F.Cu', 0.1, [(67.15, 15), (67.15, 15.25)]), ('/ethernet/PHY_TXER', 'B.Cu', 0.1, [(67.15, 15.25), (67.15, 17.35), (66.2, 18.3)]), ('/ethernet/PHY_TXER', 'F.Cu', 0.1, [(66.2, 18.3), (66.05, 18.45), (65.75, 18.45), (65.5, 18.2), (64.6, 18.2), (64.35, 18.45), (64.3, 18.45), (64.25, 18.5), (64.2, 18.5), (64.2, 18.55), (64.15, 18.6), (64.15, 19.35), (63.65, 19.85), (62.9, 19.85)])],
        "vias": [('/ethernet/PHY_TXER', 67.15, 15.25), ('/ethernet/PHY_TXER', 66.2, 18.3)]},
    "/ethernet/PHY_RXER#0": {"tracks": [('/ethernet/PHY_RXER', 'F.Cu', 0.1, [(60.05, 30.25), (60.05, 27.5), (61.7, 25.85), (61.7, 24.25)])],
        "vias": []},
    "/C5_EN#0": {"tracks": [('/C5_EN', 'F.Cu', 0.1, [(30.8, 16.05), (30.55, 15.8), (29.45, 15.8)]), ('/C5_EN', 'B.Cu', 0.1, [(29.45, 15.8), (26.55, 15.8), (26.15, 16.2), (26.15, 16.45)]), ('/C5_EN', 'F.Cu', 0.1, [(26.15, 16.45), (26, 16.6), (26, 18.75), (25.75, 19)])],
        "vias": [('/C5_EN', 29.45, 15.8), ('/C5_EN', 26.15, 16.45)]},
    "/ethernet/PHY_CRS#0": {"tracks": [('/ethernet/PHY_CRS', 'F.Cu', 0.1, [(64.05, 29.45), (64.05, 28.95)]), ('/ethernet/PHY_CRS', 'B.Cu', 0.1, [(64.05, 28.95), (64.05, 28.2), (62.25, 26.4), (62.05, 26.4), (61.3, 25.65), (61.3, 24.85)]), ('/ethernet/PHY_CRS', 'F.Cu', 0.1, [(61.3, 24.85), (61.3, 24.25)])],
        "vias": [('/ethernet/PHY_CRS', 64.05, 28.95), ('/ethernet/PHY_CRS', 61.3, 24.85)]},
    "/ethernet/PHY_REGOUT#0": {"tracks": [('/ethernet/PHY_REGOUT', 'F.Cu', 0.2, [(65.25, 27.45), (65.25, 27.15)]), ('/ethernet/PHY_REGOUT', 'B.Cu', 0.2, [(65.25, 27.15), (65.25, 25.1), (64.95, 24.8), (64.95, 24.2), (66.35, 22.8), (66.35, 22.3)]), ('/ethernet/PHY_REGOUT', 'F.Cu', 0.2, [(66.35, 22.3), (66.25, 22.2), (63.85, 22.2)])],
        "vias": [('/ethernet/PHY_REGOUT', 65.25, 27.15), ('/ethernet/PHY_REGOUT', 66.35, 22.3)]},
    "/ethernet/PHY_REGOUT#1": {"tracks": [('/ethernet/PHY_REGOUT', 'F.Cu', 0.2, [(63.85, 22.2), (66.75, 22.2), (66.85, 22.3)]), ('/ethernet/PHY_REGOUT', 'B.Cu', 0.2, [(66.85, 22.3), (68.7, 22.3), (68.8, 22.2)]), ('/ethernet/PHY_REGOUT', 'F.Cu', 0.2, [(68.8, 22.2), (69.1, 22.2)])],
        "vias": [('/ethernet/PHY_REGOUT', 66.85, 22.3), ('/ethernet/PHY_REGOUT', 68.8, 22.2)]},
    "/ethernet/PHY_3V3#4": {"tracks": [('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(63.85, 20.95), (65.25, 20.95), (65.3, 20.9)]), ('/ethernet/PHY_3V3', 'B.Cu', 0.2, [(65.3, 20.9), (65.3, 23.15), (64, 24.45), (64, 26.1)]), ('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(64, 26.1), (63.75, 26.35)])],
        "vias": [('/ethernet/PHY_3V3', 65.3, 20.9), ('/ethernet/PHY_3V3', 64, 26.1)]},
    "/display/LED_A#2": {"tracks": [('/display/LED_A', 'F.Cu', 0.2, [(26.65, 43.2), (26.05, 43.8), (26.05, 47.05)])],
        "vias": []},
    "/display/LED_A#1": {"tracks": [('/display/LED_A', 'F.Cu', 0.2, [(26.65, 42.5), (26.2, 42.05), (26.2, 41.3), (24.55, 39.65)])],
        "vias": []},
    "/ethernet/PHY_3V3#0": {"tracks": [('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(68.45, 16.35), (68.3, 16.2), (65.85, 16.2), (65.5, 16.55)])],
        "vias": []},
    "/ethernet/PHY_3V3#1": {"tracks": [('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(65.5, 17.25), (65.75, 17.5)]), ('/ethernet/PHY_3V3', 'B.Cu', 0.2, [(65.75, 17.5), (65.75, 18.75), (66.3, 19.3)]), ('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(66.3, 19.3), (66.3, 19.6)])],
        "vias": [('/ethernet/PHY_3V3', 65.75, 17.5), ('/ethernet/PHY_3V3', 66.3, 19.3)]},
    "/ethernet/PHY_3V3#2": {"tracks": [('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(66.3, 20.3), (65.65, 20.95), (63.85, 20.95)])],
        "vias": []},
    "5V_SYS#1": {"tracks": [('5V_SYS', 'B.Cu', 0.2, [(54.25, 50.3), (52.1, 50.3)]), ('5V_SYS', 'F.Cu', 0.2, [(52.1, 50.3), (51.8, 50.3)])],
        "vias": [('5V_SYS', 52.1, 50.3)]},
    "/display/LED_A#3": {"tracks": [('/display/LED_A', 'F.Cu', 0.2, [(26.05, 47.95), (26.05, 49.75), (26.35, 50.05)])],
        "vias": []},
    "/ethernet/PHY_3V3#9": {"tracks": [('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(61.3, 29.6), (61.3, 30), (60, 31.3)])],
        "vias": []},
    "/ethernet/PHY_3V3#5": {"tracks": [('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(63.35, 26.65), (62.9, 27.1), (61.7, 27.1), (61.35, 27.45)])],
        "vias": []},
    "/display/LED_K#1": {"tracks": [('/display/LED_K', 'F.Cu', 0.2, [(28.8, 38.35), (28.8, 36.6)])],
        "vias": []},
    "/ethernet/PHY_3V3#7": {"tracks": [('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(61.6, 29.6), (61.6, 30.2), (62.35, 30.95)])],
        "vias": []},
    "/ethernet/PHY_3V3#8": {"tracks": [('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(62.65, 30.95), (63.95, 30.95), (64.1, 30.8)])],
        "vias": []},
    "/ethernet/PHY_3V3#6": {"tracks": [('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(61.3, 27.85), (61.3, 29.2)])],
        "vias": []},
    "VDD_MIPI#2": {"tracks": [('VDD_MIPI', 'F.Cu', 0.2, [(45.55, 31.15), (45.6, 31.15)])],
        "vias": []},
    "VDD_MIPI#1": {"tracks": [('VDD_MIPI', 'F.Cu', 0.2, [(45.55, 28.9), (45.6, 28.9)])],
        "vias": []},
    "VDD_MIPI#0": {"tracks": [('VDD_MIPI', 'F.Cu', 0.2, [(45.55, 27.8), (45.6, 27.8)])],
        "vias": []},
    "V_ACC#0": {"tracks": [],
        "vias": []},
    "VDD_MIPI#3": {"tracks": [('VDD_MIPI', 'B.Cu', 0.2, [(45.6, 32.2), (45.6, 35.75), (47.45, 37.6)]), ('VDD_MIPI', 'F.Cu', 0.2, [(47.45, 37.6), (47.45, 45.3)]), ('VDD_MIPI', 'B.Cu', 0.2, [(47.45, 45.3), (47.45, 45.7), (48.45, 46.7), (49.65, 46.7), (50.3, 47.35)]), ('VDD_MIPI', 'F.Cu', 0.2, [(50.3, 47.35), (50.7, 46.95), (50.7, 45.9), (50.65, 45.85), (50.65, 45.4), (52.05, 44), (52.05, 43.5), (52.45, 43.1), (52.45, 41.3), (52.35, 41.2), (52.35, 40.6), (52.05, 40.3), (52.05, 39.6)]), ('VDD_MIPI', 'B.Cu', 0.2, [(52.05, 39.6), (52.05, 36.9), (52.95, 36), (53.35, 36), (53.35, 28.5), (54.25, 27.6), (54.25, 25.15), (52.75, 23.65), (52.75, 20.55), (53.05, 20.25), (53.05, 19.5), (52.85, 19.3)]), ('VDD_MIPI', 'F.Cu', 0.2, [(52.85, 19.3), (52.85, 18.95)])],
        "vias": [('VDD_MIPI', 47.45, 37.6), ('VDD_MIPI', 47.45, 45.3), ('VDD_MIPI', 50.3, 47.35), ('VDD_MIPI', 52.05, 39.6), ('VDD_MIPI', 52.85, 19.3)]},
    "/ethernet/PHY_3V3#3": {"tracks": [('/ethernet/PHY_3V3', 'F.Cu', 0.1, [(63.75, 21), (64.2, 21), (64.3, 20.9)]), ('/ethernet/PHY_3V3', 'B.Cu', 0.1, [(64.3, 20.9), (64.3, 23.5)]), ('/ethernet/PHY_3V3', 'F.Cu', 0.1, [(64.3, 23.5), (63.95, 23.85), (63.5, 23.85)]), ('/ethernet/PHY_3V3', 'B.Cu', 0.1, [(63.5, 23.85), (63.5, 23.25), (60.6, 20.35), (60.6, 19.3)]), ('/ethernet/PHY_3V3', 'F.Cu', 0.1, [(60.6, 19.3), (60.15, 18.85), (59.85, 18.85), (59.85, 17.85), (59.75, 17.75), (58.95, 17.75), (58.85, 17.85), (56.9, 17.85)]), ('/ethernet/PHY_3V3', 'B.Cu', 0.1, [(56.9, 17.85), (56.05, 18.7), (56.05, 21.65), (55.75, 21.95)]), ('/ethernet/PHY_3V3', 'F.Cu', 0.1, [(55.75, 21.95), (55.85, 22.05), (58.2, 22.05), (58.25, 22.1), (59.5, 22.1), (59.6, 22.2)])],
        "vias": [('/ethernet/PHY_3V3', 64.3, 20.9), ('/ethernet/PHY_3V3', 64.3, 23.5), ('/ethernet/PHY_3V3', 63.5, 23.85), ('/ethernet/PHY_3V3', 60.6, 19.3), ('/ethernet/PHY_3V3', 56.9, 17.85), ('/ethernet/PHY_3V3', 55.75, 21.95)]},
    "/ethernet/PHY_3V3#10": {"tracks": [('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(63.85, 20.95), (64.75, 20.95), (64.8, 20.9)]), ('/ethernet/PHY_3V3', 'B.Cu', 0.2, [(64.8, 20.9), (65.15, 20.9), (65.45, 20.6), (65.45, 18.2), (66.05, 17.6), (66.05, 12.2), (64.8, 10.95), (61.6, 10.95), (58.3, 14.25)]), ('/ethernet/PHY_3V3', 'F.Cu', 0.2, [(58.3, 14.25), (58.3, 15)])],
        "vias": [('/ethernet/PHY_3V3', 64.8, 20.9), ('/ethernet/PHY_3V3', 58.3, 14.25)]},
    "/PWR_SRC_ST#0b": {"tracks": [('/PWR_SRC_ST', 'F.Cu', 0.1, [(28.95, 22.8), (28.95, 22.15), (29.5, 21.6), (29.5, 21.45), (29.7, 21.25), (33.7, 21.25), (35.3, 19.65), (36.5, 19.65), (37.55, 18.6), (37.55, 17.8)]), ('/PWR_SRC_ST', 'B.Cu', 0.1, [(37.55, 17.8), (37.55, 17.65), (34.9, 15), (34.5, 15), (33.6, 14.1), (33.6, 13.45)]), ('/PWR_SRC_ST', 'F.Cu', 0.1, [(33.6, 13.45), (33.6, 12.25), (34, 11.85), (34, 11.6), (34.3, 11.3), (35, 11.3), (35.5, 10.8), (35.65, 10.8), (35.7, 10.75), (35.7, 9.25), (36, 8.95), (36, 7.4)]), ('/PWR_SRC_ST', 'B.Cu', 0.1, [(36, 7.4), (36.4, 7), (36.85, 7), (37.05, 6.8), (37.95, 6.8), (38.15, 7), (42.35, 7), (42.6, 6.75), (43.5, 6.75), (43.7, 6.95), (43.75, 6.9), (46.3, 6.9), (46.65, 7.25), (46.65, 7.3), (51.25, 7.3), (54, 10.05), (64.35, 10.05), (67.05, 12.75), (67.05, 14.55), (68.4, 15.9), (68.4, 21.7)]), ('/PWR_SRC_ST', 'F.Cu', 0.1, [(68.4, 21.7), (68.4, 23.45), (69.15, 24.2), (69.15, 57.65), (65.35, 61.45), (65.35, 61.7)])],
        "vias": [('/PWR_SRC_ST', 37.55, 17.8), ('/PWR_SRC_ST', 33.6, 13.45), ('/PWR_SRC_ST', 36, 7.4), ('/PWR_SRC_ST', 68.4, 21.7)]},
    "/misc/BUZZER_GATE#0b": {"tracks": [('/misc/BUZZER_GATE', 'F.Cu', 0.1, [(29.8, 19.35), (29.35, 19.8)]), ('/misc/BUZZER_GATE', 'B.Cu', 0.1, [(29.35, 19.8), (22.35, 19.8), (18.75, 23.4), (18.75, 48.75), (8.1, 59.4)]), ('/misc/BUZZER_GATE', 'F.Cu', 0.1, [(8.1, 59.4), (8.1, 59.65)])],
        "vias": [('/misc/BUZZER_GATE', 29.35, 19.8), ('/misc/BUZZER_GATE', 8.1, 59.4)]},
    "/USBC_CC1_SENSE#0b": {"tracks": [('/USBC_CC1_SENSE', 'B.Cu', 0.1, [(31.45, 25.75), (31.5, 25.7), (32.45, 25.7), (37.95, 31.2)]), ('/USBC_CC1_SENSE', 'F.Cu', 0.1, [(37.95, 31.2), (37.95, 35.65), (31.3, 42.3)]), ('/USBC_CC1_SENSE', 'B.Cu', 0.1, [(31.3, 42.3), (31.3, 64.25), (29.85, 65.7)]), ('/USBC_CC1_SENSE', 'F.Cu', 0.1, [(29.85, 65.7), (29.65, 65.9)])],
        "vias": [('/USBC_CC1_SENSE', 31.45, 25.75), ('/USBC_CC1_SENSE', 37.95, 31.2), ('/USBC_CC1_SENSE', 31.3, 42.3), ('/USBC_CC1_SENSE', 29.85, 65.7)]},
    "/expansion/ACC_IO2_PAD#1b": {"tracks": [('/expansion/ACC_IO2_PAD', 'F.Cu', 0.1, [(33.5, 56.7), (33.5, 55.9), (31.1, 53.5), (29.35, 53.5), (29.3, 53.55)]), ('/expansion/ACC_IO2_PAD', 'B.Cu', 0.1, [(29.3, 53.55), (28.85, 53.1), (28.85, 38.9), (19.1, 29.15), (19.1, 25.2), (23.1, 21.2), (26.5, 21.2), (27.35, 22.05), (29.55, 22.05)]), ('/expansion/ACC_IO2_PAD', 'F.Cu', 0.1, [(29.55, 22.05), (29.8, 22.05)])],
        "vias": [('/expansion/ACC_IO2_PAD', 29.3, 53.55), ('/expansion/ACC_IO2_PAD', 29.55, 22.05)]},
    "/expansion/ACC_IO1_PAD#1b": {"tracks": [('/expansion/ACC_IO1_PAD', 'F.Cu', 0.1, [(34.05, 56.7), (34.05, 55.5)]), ('/expansion/ACC_IO1_PAD', 'B.Cu', 0.1, [(34.05, 55.5), (31.65, 53.1), (31.65, 40.05)]), ('/expansion/ACC_IO1_PAD', 'F.Cu', 0.1, [(31.65, 40.05), (30.4, 38.8), (30.4, 35.75)]), ('/expansion/ACC_IO1_PAD', 'B.Cu', 0.1, [(30.4, 35.75), (23.25, 28.6)]), ('/expansion/ACC_IO1_PAD', 'F.Cu', 0.1, [(23.25, 28.6), (21.75, 27.1), (21.75, 25.75), (22.2, 25.3), (22.6, 25.3), (23.85, 24.05), (23.85, 23.55)]), ('/expansion/ACC_IO1_PAD', 'B.Cu', 0.1, [(23.85, 23.55), (25.85, 21.55), (26.3, 21.55)]), ('/expansion/ACC_IO1_PAD', 'F.Cu', 0.1, [(26.3, 21.55), (26.65, 21.2), (29.25, 21.2)]), ('/expansion/ACC_IO1_PAD', 'B.Cu', 0.1, [(29.25, 21.2), (29.3, 21.15), (34.65, 21.15), (35, 21.5)]), ('/expansion/ACC_IO1_PAD', 'F.Cu', 0.1, [(35, 21.5), (35.2, 21.7)])],
        "vias": [('/expansion/ACC_IO1_PAD', 34.05, 55.5), ('/expansion/ACC_IO1_PAD', 31.65, 40.05), ('/expansion/ACC_IO1_PAD', 30.4, 35.75), ('/expansion/ACC_IO1_PAD', 23.25, 28.6), ('/expansion/ACC_IO1_PAD', 23.85, 23.55), ('/expansion/ACC_IO1_PAD', 26.3, 21.55), ('/expansion/ACC_IO1_PAD', 29.25, 21.2), ('/expansion/ACC_IO1_PAD', 35, 21.5)]},
    "5V_SYS#1b": {"tracks": [('5V_SYS', 'B.Cu', 0.2, [(22.7, 26.7), (22.15, 26.7), (21, 27.85), (21, 28.15), (20.85, 28.3), (20.85, 28.35), (20.65, 28.55)]), ('5V_SYS', 'F.Cu', 0.2, [(20.65, 28.55), (20.65, 38), (21.65, 39), (21.65, 44.35), (18.35, 47.65), (18.35, 50.45), (9.95, 58.85)])],
        "vias": [('5V_SYS', 20.65, 28.55)]},
    "/USBC_CC2_SENSE#0b": {"tracks": [('/USBC_CC2_SENSE', 'F.Cu', 0.1, [(35.55, 26.6), (35.6, 26.65)]), ('/USBC_CC2_SENSE', 'B.Cu', 0.1, [(35.6, 26.65), (35.6, 28.1), (38.3, 30.8)]), ('/USBC_CC2_SENSE', 'F.Cu', 0.1, [(38.3, 30.8), (38.3, 36.95), (37.95, 37.3)]), ('/USBC_CC2_SENSE', 'B.Cu', 0.1, [(37.95, 37.3), (37.95, 39.1), (42.15, 43.3), (42.15, 44.85)]), ('/USBC_CC2_SENSE', 'F.Cu', 0.1, [(42.15, 44.85), (42.15, 46.25)]), ('/USBC_CC2_SENSE', 'B.Cu', 0.1, [(42.15, 46.25), (42, 46.4), (42, 54), (42.5, 54.5)]), ('/USBC_CC2_SENSE', 'F.Cu', 0.1, [(42.5, 54.5), (42.65, 54.5), (42.75, 54.6)])],
        "vias": [('/USBC_CC2_SENSE', 35.6, 26.65), ('/USBC_CC2_SENSE', 38.3, 30.8), ('/USBC_CC2_SENSE', 37.95, 37.3), ('/USBC_CC2_SENSE', 42.15, 44.85), ('/USBC_CC2_SENSE', 42.15, 46.25), ('/USBC_CC2_SENSE', 42.5, 54.5)]},
    "/expansion/ACC_ID#1b": {"tracks": [('/expansion/ACC_ID', 'F.Cu', 0.1, [(32, 57.05), (31.75, 57.3), (31.75, 58.1), (32.55, 58.9), (32.85, 58.9), (32.95, 59), (33.1, 59), (33.85, 59.75), (33.85, 60.05), (35.15, 61.35), (36.25, 61.35)]), ('/expansion/ACC_ID', 'B.Cu', 0.1, [(36.25, 61.35), (39.35, 61.35), (40.75, 62.75)])],
        "vias": [('/expansion/ACC_ID', 36.25, 61.35)]},
    "/expansion/ACC_ID#0b": {"tracks": [('/expansion/ACC_ID', 'F.Cu', 0.1, [(32, 57.05), (31.6, 57.45), (31.6, 58.75), (31.4, 58.95), (31.05, 58.95), (30.6, 59.4), (30.6, 60.5), (29.15, 61.95), (28.95, 61.95), (28.1, 62.8), (28.1, 64.8)])],
        "vias": []},
    "/PWR_SRC_ST#1b": {"tracks": [('/PWR_SRC_ST', 'F.Cu', 0.1, [(64.85, 62.1), (64.6, 62.35), (62.4, 62.35), (61.85, 62.9)]), ('/PWR_SRC_ST', 'B.Cu', 0.1, [(61.85, 62.9), (61.85, 64.4), (58.85, 67.4)])],
        "vias": [('/PWR_SRC_ST', 61.85, 62.9)]},
    "/expansion/ACC_IO1_PAD#0b": {"tracks": [('/expansion/ACC_IO1_PAD', 'F.Cu', 0.1, [(34.1, 57.05), (34.35, 57.3), (34.35, 59.2), (34.4, 59.25), (34.4, 59.45)]), ('/expansion/ACC_IO1_PAD', 'B.Cu', 0.1, [(34.4, 59.45), (34.4, 60.5), (35.9, 62), (37.3, 62), (37.85, 62.55)])],
        "vias": [('/expansion/ACC_IO1_PAD', 34.4, 59.45)]},
    "/expansion/ACC_IO2_PAD#0b": {"tracks": [('/expansion/ACC_IO2_PAD', 'F.Cu', 0.1, [(33.6, 56.7), (33.6, 56.45)]), ('/expansion/ACC_IO2_PAD', 'B.Cu', 0.1, [(33.6, 56.45), (33.6, 60.6)]), ('/expansion/ACC_IO2_PAD', 'F.Cu', 0.1, [(33.6, 60.6), (35.25, 62.25)])],
        "vias": [('/expansion/ACC_IO2_PAD', 33.6, 56.45), ('/expansion/ACC_IO2_PAD', 33.6, 60.6)]},
    "/expansion/ACC_INT_N_PAD#0b": {"tracks": [('/expansion/ACC_INT_N_PAD', 'F.Cu', 0.1, [(32.5, 56.7), (32.5, 56.45)]), ('/expansion/ACC_INT_N_PAD', 'B.Cu', 0.1, [(32.5, 56.45), (32.5, 58.35), (32, 58.85)]), ('/expansion/ACC_INT_N_PAD', 'F.Cu', 0.1, [(32, 58.85), (31.55, 59.3), (31.55, 59.45), (31.4, 59.6), (31.4, 61.4), (32.25, 62.25)])],
        "vias": [('/expansion/ACC_INT_N_PAD', 32.5, 56.45), ('/expansion/ACC_INT_N_PAD', 32, 58.85)]},
    "VBUS#1b": {"tracks": [('VBUS', 'F.Cu', 0.2, [(64.9, 66.15), (64.9, 66.5), (64.15, 67.25), (62.45, 67.25)])],
        "vias": []},
    "VBUS#0b": {"tracks": [('VBUS', 'F.Cu', 0.2, [(67, 65.85), (66.65, 65.5), (65.65, 65.5), (65.3, 65.85)])],
        "vias": []},
    "VBUS#2b": {"tracks": [],
        "vias": []},
    "/expansion/ACC_INT_N_PAD#1b": {"tracks": [('/expansion/ACC_INT_N_PAD', 'F.Cu', 0.1, [(32.55, 56.7), (30.2, 54.35)]), ('/expansion/ACC_INT_N_PAD', 'B.Cu', 0.1, [(30.2, 54.35), (30.2, 38.65), (20.3, 28.75), (20.3, 27.45), (20.65, 27.1)]), ('/expansion/ACC_INT_N_PAD', 'F.Cu', 0.1, [(20.65, 27.1), (20.6, 27.1), (20.15, 26.65), (20.15, 25.2), (20.3, 25.05)]), ('/expansion/ACC_INT_N_PAD', 'B.Cu', 0.1, [(20.3, 25.05), (21.45, 23.9), (24.85, 23.9), (25.15, 24.2), (26, 24.2), (26.25, 23.95), (26.35, 23.95), (26.4, 23.9), (29.95, 23.9), (30.2, 24.15), (31.1, 24.15), (31.2, 24.05), (31.65, 24.05), (31.8, 24.2), (32.55, 24.2), (33.6, 23.15), (33.6, 22.6)]), ('/expansion/ACC_INT_N_PAD', 'F.Cu', 0.1, [(33.6, 22.6), (33.7, 22.5), (34.6, 22.5), (35.2, 23.1)])],
        "vias": [('/expansion/ACC_INT_N_PAD', 30.2, 54.35), ('/expansion/ACC_INT_N_PAD', 20.65, 27.1), ('/expansion/ACC_INT_N_PAD', 20.3, 25.05), ('/expansion/ACC_INT_N_PAD', 33.6, 22.6)]},
    "/expansion/ACC_ID#2b": {"tracks": [('/expansion/ACC_ID', 'F.Cu', 0.1, [(32, 56.7), (29.7, 54.4)]), ('/expansion/ACC_ID', 'B.Cu', 0.1, [(29.7, 54.4), (29.7, 38.75), (25.9, 34.95), (25.9, 34.65), (20.1, 28.85), (20.1, 27.15), (20.6, 26.65), (20.6, 26.6)]), ('/expansion/ACC_ID', 'F.Cu', 0.1, [(20.6, 26.6), (20.6, 26.5), (20.4, 26.3), (20.4, 26.2), (20.35, 26.15), (20.35, 25.65), (20.4, 25.6), (20.4, 25.45), (20.8, 25.05)]), ('/expansion/ACC_ID', 'B.Cu', 0.1, [(20.8, 25.05), (21.6, 24.25), (24.7, 24.25)]), ('/expansion/ACC_ID', 'F.Cu', 0.1, [(24.7, 24.25), (24.9, 24.25), (25.3, 23.85)]), ('/expansion/ACC_ID', 'B.Cu', 0.1, [(25.3, 23.85), (25.45, 23.7), (30.5, 23.7), (30.55, 23.65), (30.95, 23.65), (31, 23.7), (31.75, 23.7), (31.85, 23.8), (31.95, 23.8), (32, 23.85)]), ('/expansion/ACC_ID', 'F.Cu', 0.1, [(32, 23.85), (32.4, 24.25)])],
        "vias": [('/expansion/ACC_ID', 29.7, 54.4), ('/expansion/ACC_ID', 20.6, 26.6), ('/expansion/ACC_ID', 20.8, 25.05), ('/expansion/ACC_ID', 24.7, 24.25), ('/expansion/ACC_ID', 25.3, 23.85), ('/expansion/ACC_ID', 32, 23.85)]},
}
