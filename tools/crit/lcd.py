"""Group lcd: the panel's supply and control lines at J2 and the backlight converter.

J2 (FH34SRJ-20S-0.5SH, (37.31, 50.03), rot 180) has the DSI pairs of dsi.py in pads 3..10. This group takes the rest:
  - north of the pad row, under J2's body, a staircase of vias: pad 19 LED_K (y 46.3), 17 LED_A (46.9), 14 LCD_IOVCC
    (47.5), 12 LCD_RESX (48.1), F.Cu stubs north into them; from there B.Cu lines west, between the clock's via pair /
    J2's ground vias (y 48.6 and south) and the DSI meanders (In2.Cu, y 45.36 and north), then north-west into the
    backlight block: LED_K and LED_A to vias at TP403 and TP402, LCD_IOVCC and LCD_RESX along the block's south edge
    (y 44.8 and 45.35) to the level shifter's corner.
  - south of the pad row on F.Cu, nested: pad 15 3V3 east along y 51.1 to C402 (100 nF) and C401 (4.7 uF), a 3V3 via
    beside C401; pad 13 LCD_TE along y 51.75 round them to TP401 (the line has no other end: J2.13 to TP401 only).
  - J2's two shell pads (MP) to ground: the east one by a via east of D0's lane, the west one by F.Cu into pad 1.
  - the backlight converter U8 (TPS61169) as tps61169.pdf p.16 (7.5.1, Figure 7-15) asks: the SW node short and wide
    (D401's anode 2.4 mm from U8 pin 1, pad centres; L401 pad 2's edge 0.96 mm from pin 1's pad; 0.8 and 0.4 mm
    copper), C405 (CIN) 1.9 mm from VIN (pad centres) with its 3V3 and GND vias, the FB resistor R409 (5.1 ohm) under U8's FB pin with its ground led to U8's GND pin and
    that pin's via (TI: signal ground joined at one point close to the GND pin), C404 (COUT) 2.0 mm from D401's
    cathode with two ground vias into In1.Cu, which lies 0.1 mm under F.Cu all over the block. LED_A, LED_K and
    BL_SW are 0.25 mm or wider (net class Power asks 0.2; the backlight is 12 LEDs at 40 mA typical, VF 18.6 V,
    KD040WXFID017.pdf p.13; R409 5.1 ohm sets 40 mA, tools/sheets/display.py; L401's peak is about 0.8 A,
    tps61169.pdf p.12, so the SW copper is 0.4 to 0.8 mm).
  - the panel's IO supply U11 (TLV75518P, 1.8 V) and the reset level shifter U12 (SN74LVC1T45) in the block's west
    part, west of D401: C406 at U11's input and C407 at its output beside the pins (tlv755p.pdf p.21, 7.4.1), the EP
    on a ground via (thermal pad soldered, same page), C408 at U12's VCCA and C409 at its VCCB (sn74lvc1t45.pdf p.17,
    8.4.1), R404 (LCD_RST_N pull-up) at U12's A pin. 3V3 from In4.Cu by a via at every 3V3 place, GND likewise.
  - LCD_BL_PWM (U8 pin 4 to R411 pad 1) and LCD_RST_N (U12 pin 3 to R404 pad 2): the local link only; the
    line from the P4's west exits (tools/crit/long.py) ends at a via, and B.Cu x 27.2..28.4 and x 17.9..18.5 are
    kept free of this group's vias from the block's north edge down to them.
No via of this group stands in the DSI pairs' In2.Cu lanes (dsi.NO_VIA); all of them are 0.3 mm or more from the
lanes' copper.
"""
import route

GVIA = (0.4, 0.2)

PLACE = {
    # east of J2: the panel's VCI decoupling on pad 15's line, the TE test pad at the end of pad 13's line
    "C401": (45.45, 50.3, 90), "C402": (44.15, 50.5, 90), "TP401": (46.85, 47.6, 0),
    # backlight converter: L401 and D401 south of the flash block N4, R409 under U8's FB pin, C404 south of R409,
    # R410 with its LED_A pad north on the LED_A line, TP403 on the LED_K line's via
    "L401": (19.6, 36.95, 0), "U8": (24.4, 39.6, 0), "D401": (21.4, 41.6, 90), "C405": (25, 37.3, 0),
    "R409": (24.15, 41.6, 180), "C404": (24.35, 43.55, 0), "R410": (26.8, 42.7, 270), "R411": (26.6, 40.3, 90),
    "TP402": (29.9, 43.2, 0), "TP403": (29.9, 40.35, 0),
    # IO supply and level shifter in the block's west (east of J2, beside D0's lane, is too narrow for them)
    "U11": (16.6, 40.5, 180), "C406": (14.6, 40.8, 90), "C407": (18.6, 40.8, 90), "C409": (19.65, 40.8, 90),
    "U12": (18.9, 43.2, 0), "C408": (17.1, 43.0, 270), "R404": (17.4, 44.75, 0),
}
ZONES = []
# U11's exposed pad on its ground via (tlv755p.pdf p.21). U12's ground pin has no via in it: the pour reaches it from
# one side only, where two thermal spokes do not fit, so it is joined solidly too (its own track serves it).
VIA_IN_PAD = [("U11", "7"), ("U12", "2")]

LED_A, LED_K, BL_SW = "/display/LED_A", "/display/LED_K", "/display/BL_SW"
IOVCC, RESX, TE = "/display/LCD_IOVCC", "/display/LCD_RESX", "/display/LCD_TE"
RST, PWM = "/LCD_RST_N", "/LCD_BL_PWM"

# J2's staircase (via y per pad) and the B.Cu lines' corners
STAIR = {19: (LED_K, 0.25, 46.3), 17: (LED_A, 0.25, 46.9), 14: (IOVCC, 0.2, 47.5), 12: (RESX, 0.2, 48.1)}
Y_IOVCC, Y_RESX = 44.8, 45.35      # along the block's south edge
V_LED_K, V_LED_A = (30.55, 41.5), (30.7, 43.9)
V_IOVCC, V_RESX = (20.35, 41.6), (19.95, 44.55)


def build(pad):
    p = route.Plan()

    def t(net, w, *pts, layer="F.Cu"):
        p.track(net, layer, w, list(pts))

    def v(net, x, y):
        p.via(net, x, y, *GVIA)

    j = {n: pad("J2", n) for n in range(1, 21)}
    y_row = j[1][1]
    mp_w, mp_e = (j[1][0] - 1.0, y_row - 2.5), (j[20][0] + 1.0, y_row - 2.5)

    # --- J2 north: staircase of vias, B.Cu lines west and north-west into the block
    for n, (net, w, y) in STAIR.items():
        x = j[n][0]
        t(net, w, j[n], (x, y))
        v(net, x, y)
    t(LED_K, 0.25, (j[19][0], 46.3), (35.35, 46.3), V_LED_K, layer="B.Cu")
    v(LED_K, *V_LED_K)
    t(LED_A, 0.25, (j[17][0], 46.9), (33.7, 46.9), V_LED_A, layer="B.Cu")
    v(LED_A, *V_LED_A)
    t(IOVCC, 0.2, (j[14][0], 47.5), (32.6, 47.5), (32.6 - (47.5 - Y_IOVCC), Y_IOVCC), (21.75, Y_IOVCC), (20.95, 44.0),
      (20.95, 42.2), V_IOVCC, layer="B.Cu")
    v(IOVCC, *V_IOVCC)
    t(RESX, 0.2, (j[12][0], 48.1), (32.35, 48.1), (32.35 - (48.1 - Y_RESX), Y_RESX), (20.75, Y_RESX), V_RESX,
      layer="B.Cu")
    v(RESX, *V_RESX)

    # --- J2 south: 3V3 to C402 / C401 and a via, TE round them to TP401
    c402, c401 = pad("C402", 1), pad("C401", 1)
    t("3V3", 0.3, j[15], (j[15][0], 51.1), (c402[0], 51.1), c402)
    t("3V3", 0.3, (c402[0], 51.1), (c401[0], 51.1), c401)
    t("3V3", 0.3, (c401[0], 51.1), (46.55, 51.05))
    v("3V3", 46.55, 51.05)
    for ref in ("C402", "C401"):
        g = pad(ref, 2)
        t("GND", 0.3, g, (g[0], g[1] - 0.75))
        v("GND", g[0], g[1] - 0.75)
    tp = pad("TP401", 1)
    t(TE, 0.2, j[13], (j[13][0], 51.75), (47.3, 51.75), (47.3, tp[1] + 0.5), tp)
    # shell pads
    t("GND", 0.25, mp_e, (44.1, mp_e[1]))
    v("GND", 44.1, mp_e[1])
    t("GND", 0.25, mp_w, (mp_w[0], 49.1), j[1])

    # --- backlight converter
    sw, gnd8, fb, ctrl, vin = (pad("U8", n) for n in (1, 2, 3, 4, 5))
    l1, l2, an, ca = pad("L401", 1), pad("L401", 2), pad("D401", 2), pad("D401", 1)
    t(BL_SW, 0.8, (l2[0], l2[1] + 1.45), an)                          # coil to anode
    t(BL_SW, 0.4, (an[0], sw[1]), sw)                                 # anode to SW
    for y in (l1[1] - 0.6, l1[1] + 0.6):                              # coil input from In4.Cu
        t("3V3", 0.4, (l1[0], y), (16.75, y))
        v("3V3", 16.75, y)
    c5p, c5g = pad("C405", 1), pad("C405", 2)                         # CIN
    t("3V3", 0.3, c5p, (c5p[0], 37.85), (vin[0], 38.6), vin)
    t("3V3", 0.3, c5p, (23.35, c5p[1]))
    v("3V3", 23.35, c5p[1])
    t("GND", 0.3, c5g, (26.6, c5g[1]))
    v("GND", 26.6, c5g[1])
    t("GND", 0.3, gnd8, (22.5, 39.8))                                 # U8's GND pin and its via
    v("GND", 22.5, 39.8)
    r9k, r9g = pad("R409", 1), pad("R409", 2)
    t("GND", 0.3, r9g, (22.5, r9g[1] - 0.825), (22.5, 39.8))          # R409's ground to the GND pin's via
    t(LED_K, 0.25, fb, (fb[0] + 0.508, fb[1]), (24.6, 40.78), (r9k[0], 41.155), r9k)
    r11p, r11g = pad("R411", 1), pad("R411", 2)
    t(PWM, 0.2, ctrl, (ctrl[0] + 0.612, ctrl[1]), (r11p[0] - 0.19, r11p[1]), r11p)   # local link only
    t("GND", 0.25, r11g, (r11g[0], 39.05))
    v("GND", r11g[0], 39.05)
    # LED_K: via at TP403, west between R411 and R410 into R409
    tp3 = pad("TP403", 1)
    t(LED_K, 0.25, V_LED_K, (25.2, 41.5), r9k)
    t(LED_K, 0.25, tp3, (tp3[0], 41.5))
    # LED_A: via, TP402, R410, west along y 42.45 to D401's cathode, C404 on 0.4 mm copper
    tp2, r10a, r10g = pad("TP402", 1), pad("R410", 1), pad("R410", 2)
    c4a, c4g = pad("C404", 1), pad("C404", 2)
    t(LED_A, 0.25, V_LED_A, tp2, (29.15, 42.45), (r10a[0], 42.45), r10a)
    t(LED_A, 0.25, (r10a[0], 42.45), (c4a[0], 42.45), c4a)
    t(LED_A, 0.4, ca, c4a)
    t("GND", 0.3, c4g, (26.0, c4g[1]), r10g, (27.5, r10g[1]))
    v("GND", 27.5, r10g[1])
    t("GND", 0.3, (26.0, c4g[1]), (26.0, 44.05))
    v("GND", 26.0, 44.05)

    # --- U11 (1.8 V for IOVCC)
    en, nin, out, g11, ep = (pad("U11", n) for n in (4, 6, 1, 3, 7))
    c6p, c6g = pad("C406", 1), pad("C406", 2)
    c7p, c7g = pad("C407", 1), pad("C407", 2)
    c9p, c9g = pad("C409", 1), pad("C409", 2)
    t("3V3", 0.2, en, (15.2, en[1]), (15.2, nin[1]), nin)
    t("3V3", 0.25, c6p, (15.2, nin[1]))
    t("3V3", 0.25, c6p, (c6p[0], c6p[1] + 0.75))
    v("3V3", c6p[0], c6p[1] + 0.75)
    t("GND", 0.25, c6g, (c6g[0], c6g[1] - 0.9))
    v("GND", c6g[0], c6g[1] - 0.9)
    v("GND", *ep)
    t("GND", 0.25, g11, (ep[0] + 0.3, g11[1]))
    t("GND", 0.25, c7g, (18.0, g11[1]), g11)
    t("GND", 0.25, c9g, c7g)
    t("GND", 0.25, (19.12, c7g[1]), (19.12, c7g[1] - 0.75))
    v("GND", 19.12, c7g[1] - 0.75)
    t(IOVCC, 0.25, out, c7p, c9p)
    # --- U12 (reset level shifter, A 3V3 side, B IOVCC side)
    vcca, g12, a, b, dr, vccb = (pad("U12", n) for n in (1, 2, 3, 4, 5, 6))
    t(IOVCC, 0.25, c9p, (c9p[0], vccb[1] - 0.1), vccb)
    t(IOVCC, 0.25, (c9p[0], V_IOVCC[1]), V_IOVCC)
    t(RESX, 0.2, b, (V_RESX[0], b[1] + 0.34), V_RESX)
    t("3V3", 0.2, dr, (20.35, dr[1]))
    v("3V3", 20.35, dr[1])
    c8p, c8g = pad("C408", 1), pad("C408", 2)
    t("3V3", 0.2, vcca, c8p, (16.3, 42.35))
    v("3V3", 16.3, 42.35)
    t("GND", 0.25, g12, (17.6, g12[1]), c8g, (16.3, 43.6))
    v("GND", 16.3, 43.6)
    r4p, r4n = pad("R404", 1), pad("R404", 2)
    t(RST, 0.2, a, r4n)                                               # local link only
    t("3V3", 0.2, r4p, (16.1, r4p[1]))
    v("3V3", 16.1, r4p[1])
    return p
