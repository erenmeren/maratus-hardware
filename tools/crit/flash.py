"""Group flash: the SPI flash U3 with its six series places, the FLASH_CS pull-up and its supply capacitor.

Espressif's guide (docs/reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf, section 1.3.4, PDF p.15): zero
ohm footprints in series on the SPI lines, a pull-up at FLASH_CS, 0.1 uF at the flash's supply pin. It gives no
length for these lines.

The ring ends the six lines on F.Cu at y 31.1, west to east FLASH_CS, FLASH_Q, FLASH_WP (west of C209/C210) and
FLASH_HOLD, FLASH_CK, FLASH_D (east of them). The P4's pin order is that of the flash's pins 1, 2, 3 and 7, 6, 5, so
with U3 west of the lanes (pins 5 to 8 facing them) the two halves part:
- HOLD, CK and D turn west below the others and run straight into R211, R210, R209, a column 1.2 mm east of U3's
  pins 7, 6, 5 (the clock is the shortest line);
- CS, Q and WP turn west, go north through R206, R207, R208 (three upright places side by side), on west along
  y 28.40 to 28.90 north of C238 and of pin 8, and down under the body's west edge into pins 1, 2, 3.
Nothing crosses, everything is on F.Cu, no via on a signal.
VDD_FLASH comes from the ring's via in C210's pad 1 on In2.Cu (B.Cu stays free there for the slow lines that leave the
P4 to the west and turn south), up in C238's pad 1 beside pin 8, and on under U3 on In2.Cu to a via in R212's pad 1
(the pull-up of FLASH_CS, west of pin 1) with TP202 on F.Cu.
"""
import route

W = 0.1                 # signal lines: the P4's pads are 0.2 mm wide, the ring's lanes 0.1 mm
GVIA = (0.4, 0.2)
PVIA = (0.45, 0.2)

XC = 32.6               # the column R211, R210, R209: pad 1 (P4 side) east, pad 2 on U3's pin row
PLACE = {
    "U3": (26.8, 31.805, 0),
    "R211": (XC, 31.17, 180), "R210": (XC, 32.44, 180), "R209": (XC, 33.71, 180),
    "R206": (36.35, 30.0, 90), "R207": (35.3, 30.0, 90), "R208": (34.25, 30.0, 90),     # pad 1 (P4 side) south
    "C238": (32.5, 29.75, 0),
    "R212": (21.4, 29.4, 270),
    "TP202": (19.3, 29.4, 0),
}
ZONES = []
VIA_IN_PAD = [("C238", "1"), ("C238", "2"), ("R212", "1")]

EXIT_Y = 31.1
EXITS = {"CS": 38.125, "Q": 38.435, "WP": 38.625, "HOLD": 39.525, "CK": 39.875, "D": 40.115}     # the ring's lanes
RUN = {"CS": 31.35, "Q": 31.60, "WP": 31.85, "HOLD": 32.10, "CK": 32.44, "D": 32.78}             # their runs west
NORTH = {"CS": 28.40, "Q": 28.65, "WP": 28.90}                                                   # runs north of U3
DOWN = {"Q": 24.75, "WP": 25.0}                                                                  # under U3's body
NET = "/p4-core/FLASH_"


def build(pad):
    plan = route.Plan()
    c = 0.15            # corner size

    def line(name, pts, suffix=""):
        plan.track(NET + name + suffix, "F.Cu", W, pts)

    # P4 side: the upright three
    for name, ref in (("CS", "R206"), ("Q", "R207"), ("WP", "R208")):
        x, y = EXITS[name], RUN[name]
        px, py = pad(ref, 1)
        line(name, [(x, EXIT_Y), (x, y - c), (x - c, y), (px + c, y), (px, y - c), (px, py)])
    # P4 side: the column
    for name, ref in (("HOLD", "R211"), ("CK", "R210"), ("D", "R209")):
        x, y = EXITS[name], RUN[name]
        px, py = pad(ref, 1)
        d = abs(py - y)
        pts = [(x, EXIT_Y), (x, y - c), (x - c, y), (px + d, y), (px, py)] if d > 1e-6 else [(x, EXIT_Y), (x, y - c), (x - c, y), (px, py)]
        line(name, pts)
    # flash side: the column, straight into pins 7, 6, 5
    for name, ref, pin in (("HOLD", "R211", 7), ("CK", "R210", 6), ("D", "R209", 5)):
        a, b = pad(ref, 2), pad("U3", pin)
        line(name, [a, (b[0] + 0.4, b[1])], "_F")
    # flash side: north of U3 and down under its west edge into pins 1, 2, 3
    for name, ref, pin in (("CS", "R206", 1), ("Q", "R207", 2), ("WP", "R208", 3)):
        px, py = pad(ref, 2)
        y = NORTH[name]
        ux, uy = pad("U3", pin)
        if name == "CS":        # the northmost run: straight on and down into pin 1 from the north-east
            pts = [(px, py), (px, y + c), (px - c, y), (24.4, y), (ux + 0.39, y + 0.8), (ux + 0.39, uy)]
        else:
            x = DOWN[name]
            pts = [(px, py), (px, y + c), (px - c, y), (x + c, y), (x, y + c), (x, uy - c), (x - c, uy), (ux + 0.4, uy)]
        line(name, pts, "_F")
    # the pull-up: FLASH_CS_F on from pin 1 to R212 pad 2
    line("CS", [(pad("U3", 1)[0] - 0.4, pad("U3", 1)[1]), pad("R212", 2)], "_F")

    # VDD_FLASH: In2.Cu from the ring's via in C210's pad 1 to C238 pad 1, F.Cu into pin 8; on under U3 to R212 pad 1
    vdd = "VDD_FLASH"
    ring_via = (39.075, 29.28)
    c1, p8, r1 = pad("C238", 1), pad("U3", 8), pad("R212", 1)
    plan.track(vdd, "In2.Cu", 0.3, [ring_via, (c1[0] + 0.47, ring_via[1]), c1])
    plan.via(vdd, *c1, *PVIA)
    plan.track(vdd, "F.Cu", 0.3, [c1, (p8[0] + 0.5, p8[1])])
    plan.track(vdd, "In2.Cu", 0.2, [c1, (c1[0] - 0.3, 29.45), (r1[0] + 0.56, 29.45), r1])
    plan.via(vdd, *r1, *GVIA)
    plan.track(vdd, "F.Cu", 0.2, [r1, (pad("TP202", 1)[0] + 0.51, r1[1]), pad("TP202", 1)])
    # ground: C238 pad 2 (in the pad), U3 pin 4 (beside it, under the body)
    g = pad("C238", 2)
    plan.via("GND", *g, *GVIA)
    p4 = pad("U3", 4)
    plan.track("GND", "F.Cu", 0.3, [p4, (p4[0] + 1.3, p4[1])])
    plan.via("GND", p4[0] + 1.3, p4[1], *GVIA)
    return plan
