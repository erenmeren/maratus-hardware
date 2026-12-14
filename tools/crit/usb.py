"""USB group: both USB pairs of the P4, on F.Cu only, 90 ohm (W90, GAP), no signal via.

USB-C port (since 2026-12-13, bottom option A: J1 in the middle of the bottom edge, P1 4.5 mm higher above it):
U1.52 (D-) / U1.53 (D+) -> R702 / R701 (22R, next to the P4) -> down x = 53.0 -> west along y 53.7, under J2's
east end and past the accessory pair's run (0.47 mm between the pairs) -> south along x = 37.0 -> D701 (USBLC6-2SC6
at (37, 56.85), lines straight through its two outer columns: D- pins 3-4 west, D+ pins 1-6 east) -> on south
through P1's middle column, between a6/a5 and b6/b5 (0.39 mm to the round pads) -> J1 B7 / B6. The two corners turn
opposite ways, so the pair's skew stays small. D701 is 8 mm of track from J1's pads (TI and ST: as close to the
connector as possible; nearer is P1's field). Its GND pin 2 has a via in the opening above it; its VBUS pin 5 a via
between its two rows, from which the power group's B.Cu branch runs west and down to J1's VBUS pads.
J1's A6-B6 and B7-A7 joins are drawn here exactly as tools/pcb.py bridge_usb() draws them (Plan.apply and
bridge_usb() both skip a track that is already there), so that the harness board is joined to A6 / A7.
CC1 and CC2 leave J1's pads north into the 1.4 mm between them and P1's row b: CC1 west to R101 (5.1k to GND) and
R103 (100k, the P4's sense line) west of J1; CC2 east and up through P1's column between b4/b3 and a4/a3 to R102
and R105 north of the field. J1's GND pads join the shell's front tabs (plated holes, on the ground plane).

Accessory port: U1.49 (D-) / U1.50 (D+) -> south along x = 48.5 -> D603 (TPD4E05U06) at the foot of that run:
the pair opens round the part, D- passes its west column with a stub into pad 2, D+ touches pad 1 at the north end
and goes round the east column; pads 3 and 8 (GND) are joined under the body and go to one GND via east of pad 8;
the pair closes again on the run west under J2 along y = 52.8 -> south at x = 27.6 -> P1 a9 / a8 (row a at y 60
since 2026-12-13; the buzzer that stood there moved to the bottom edge).
D603 stands where it stood when the strip below J2 was kept free for the Newhaven panel's tail: TI asks for the
TVS "as close to the connector as possible" (docs/reference/tpd4e05u06.pdf, section 7.4.1, p.16). Line capacitance
0.5 pF typical (DQA, p.7, section 5.4), under the 1 pF Espressif asks for.
"""
import math
import sys

import mech  # noqa: E402
import route  # noqa: E402
from critical import GAP, GVIA, W90  # noqa: E402
from route import bump, length, offset  # noqa: E402

H = (W90 + GAP) / 2          # half pitch of the 90 ohm pair
PWR = 0.2                    # supply track: the widest that enters the P4's 0.2 mm pads

D603_C = (49.028, 51.6)      # pad 1 (D+) at x 48.643
D701_C = (37.0, 56.85)       # in the pair's run south to J1, between the corner and P1's row a (since 2026-12-13)
R701_X = 53.006              # makes USBC_DP (pin 53 to R701) as long as USBC_DN (pin 52 to R702)
Y_RUN = 53.7                 # the USB-C pair's run west to x = 37 (0.9 mm south of the accessory pair's)

PLACE = {
    "R701": (R701_X, 26.35, 180), "R702": (51.9, 27.5, 180),
    "C214": (49.85, 27.85, 0), "C215": (49.85, 28.97, 0), "C216": (50.4, 30.37, 0), "R203": (50.0, 31.77, 180),
    "D603": (D603_C[0], D603_C[1], 0), "R609": (51.3, D603_C[1], 0),
    "D701": (D701_C[0], D701_C[1], -90),
    # CC pull-downs (5.1k) and the 100k resistors into the P4's sense lines
    "R101": (30.5, 65.6, -90), "R103": (29.4, 65.6, -90),
    "R105": (43.0, 55.3, 90), "R102": (44.55, 56.8, 0),
}
ZONES = []


def plen(pts, pad_a=None, pad_b=None):
    """Track length plus the distance from each end to the pad centre it lies in (as check_layout counts it)."""
    out = length(pts)
    if pad_a:
        out += math.dist(pts[0], pad_a)
    if pad_b:
        out += math.dist(pts[-1], pad_b)
    return out


def bumps(pts, a, b, extra, side, hmax=0.3):
    """pts with its straight piece a-b replaced by n small bumps to `side` that add `extra` in all."""
    i = next(k for k in range(len(pts) - 1) if math.dist(pts[k], a) < 1e-6 and math.dist(pts[k + 1], b) < 1e-6)
    n = max(1, math.ceil(extra / (2 * (math.sqrt(2) - 1) * hmax)))
    cuts = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
    mid = [q for u, v in zip(cuts, cuts[1:]) for q in bump(u, v, extra / n, side, 0.25)]
    return route.clean(pts[:i] + mid + pts[i + 2:])


def split(pts, a, b, at):
    """Inserts points `at` (on the piece a-b, in order) so that a bump can go between two of them."""
    i = next(k for k in range(len(pts) - 1) if math.dist(pts[k], a) < 1e-6 and math.dist(pts[k + 1], b) < 1e-6)
    return pts[:i + 1] + list(at) + pts[i + 1:]


def equal(dp, dn, lp, ln, piece, side_dp=1, side_dn=-1, hmax=0.3):
    """Bumps on the shorter line, on `piece` (a, b of that line), away from the partner."""
    if lp > ln:
        return dp, bumps(dn, *piece["dn"], lp - ln, side_dn, hmax)
    return bumps(dp, *piece["dp"], ln - lp, side_dp, hmax), dn


def usbc(pad, plan):
    U = {n: pad("U1", n) for n in (52, 53)}
    # P4 to the series resistors: D- leaves the bottom row south, D+ the right column east
    dn = [U[52], (U[52][0], 26.95), (50.84, 26.95), pad("R702", 2)]
    dp = [U[53], (pad("R701", 2)[0] - 0.475, U[53][1]), pad("R701", 2)]
    plan.track("/USBC_DN", "F.Cu", W90, dn)
    plan.track("/USBC_DP", "F.Cu", W90, dp)
    lens = {"/USBC_DN": plen(dn), "/USBC_DP": plen(dp)}

    # resistors to J1: down the corridor, west along Y_RUN, south along x = USB_X through D701 and P1's field
    x, xs = 53.0, mech.USB_X
    cx, cy = D701_C
    r1, r2 = pad("R701", 1), pad("R702", 1)
    p_c, n_c = pad("D701", 1)[0], pad("D701", 3)[0]
    yf = Y_RUN + 0.5                           # the pair opens here for D701's columns
    y_c = pad("D701", 6)[1] + 0.66             # and closes again below its bottom pads
    centre = [(x, 30.0), (x, 30.7), (x, 39.3), (x, Y_RUN - 0.5), (x - 0.5, Y_RUN), (xs + 0.5, Y_RUN), (xs, yf)]
    b6, b7 = pad("J1", "B6"), pad("J1", "B7")
    dp = [r1, (r1[0], 26.5), (x + H, 26.5 + r1[0] - x - H)] + offset(centre, H)
    dp += [(p_c, yf + p_c - xs - H), (p_c, y_c), (xs + H, y_c + p_c - xs - H), (xs + H, 64.3),
           (b6[0], 64.3 + b6[0] - xs - H), (b6[0], 65.5)]
    dn = [r2, (x - H, r2[1] + x - H - r2[0])] + offset(centre, -H)
    dn += [(n_c, yf + xs - H - n_c), (n_c, y_c), (xs - H, y_c + xs - H - n_c), (xs - H, 64.3),
           (b7[0], 64.3 + xs - H - b7[0]), (b7[0], b7[1] - 0.655)]   # ends on the start of the B7-A7 join, not in B7
    dp, dn = route.clean(dp), route.clean(dn)
    # J1's joins, as tools/pcb.py bridge_usb(): D+ B6-A6 below the row, D- B7-A7 above it, 0.1 mm
    a6, a7 = pad("J1", "A6"), pad("J1", "A7")
    y = b6[1]
    br_p = [b6, (b6[0], y + 0.655), (b6[0] - 0.18, y + 0.835), (a6[0] + 0.18, y + 0.835), (a6[0], y + 0.655), a6]
    br_n = [b7, (b7[0], y - 0.655), (b7[0] + 0.18, y - 0.835), (a7[0] - 0.18, y - 0.835), (a7[0], y - 0.655), a7]
    lp = plen(dp, None, b6) + length(br_p)
    ln = length(dn) + length(br_n[1:])
    # the bumps go on 30.7..39.3, 0.35 mm deep: west of the corridor VDD_MIPI's tracks reach x 52.55 from y 39.4 to 45.5
    piece = {"dp": ((x + H, 30.7), (x + H, 39.3)), "dn": ((x - H, 30.7), (x - H, 39.3))}
    dp, dn = equal(dp, dn, lp, ln, piece, hmax=0.35)
    print(f"  USB-C skew before the bumps {lp - ln:+.3f} mm", file=sys.stderr)
    plan.track("/USBC_CONN_DP", "F.Cu", W90, dp)
    plan.track("/USBC_CONN_DN", "F.Cu", W90, dn)
    plan.track("/USBC_CONN_DP", "F.Cu", 0.1, br_p)
    plan.track("/USBC_CONN_DN", "F.Cu", 0.1, br_n)
    lens["/USBC_CONN_DP"] = plen(dp, None, b6) + length(br_p)
    lens["/USBC_CONN_DN"] = length(dn) + length(br_n[1:])
    # D701: GND pin 2 to a via in the opening above it; VBUS pin 5 is joined by the
    # power group through a via between its two rows
    g2 = pad("D701", 2)
    gv = (cx, g2[1] - 0.66 - 0.25)              # between the opening lines, 0.18 mm from each
    plan.track("GND", "F.Cu", PWR, [g2, gv])
    plan.via("GND", *gv, *GVIA)
    # J1's GND pads to the shell's front tabs
    for gp, tab in (("A1", -1), ("B1", 1)):
        g = pad("J1", gp)
        plan.track("GND", "F.Cu", 0.3, [g, (xs + tab * 3.9, g[1])])
    # CC1: north into the gap under row b, west to R101 and R103
    ycc = 64.15
    c1, c2 = pad("J1", "A5"), pad("J1", "B5")
    q101, q103 = pad("R101", 1), pad("R103", 1)
    plan.track("/power/USBC_CC1", "F.Cu", 0.1, [c1, (c1[0], ycc), (q103[0], ycc), q103])
    plan.track("/power/USBC_CC1", "F.Cu", 0.1, [(q101[0], ycc), q101])
    g101 = pad("R101", 2)
    plan.track("GND", "F.Cu", PWR, [g101, (g101[0], g101[1] + 0.75)])
    plan.via("GND", g101[0], g101[1] + 0.75, *GVIA)
    # CC2: north, east under row b, north through the column between b4/b3 and a4/a3 to R105, branch to R102
    xc2 = (pad("P1", "b4")[0] + pad("P1", "b3")[0]) / 2
    q105, q102 = pad("R105", 1), pad("R102", 1)
    plan.track("/power/USBC_CC2", "F.Cu", 0.1, [c2, (c2[0], ycc), (xc2, ycc), q105])
    plan.track("/power/USBC_CC2", "F.Cu", 0.1, [(xc2, q102[1]), q102])
    g102 = pad("R102", 2)
    plan.track("GND", "F.Cu", PWR, [g102, (g102[0] + 0.6, g102[1] - 0.45)])
    plan.via("GND", g102[0] + 0.6, g102[1] - 0.45, *GVIA)
    return lens


def acc(pad, plan):
    cx, cy = D603_C
    s_n, s_p = pad("U1", 49), pad("U1", 50)
    x0 = (s_n[0] + s_p[0]) / 2
    xn, xp = x0 - H, x0 + H                    # 48.357 / 48.643
    p1, p2 = pad("D603", 1), pad("D603", 2)
    xw = p2[0] - 0.275 - 0.1 - W90 / 2 - 0.01  # D- past the west column
    xe = 50.38                                 # D+ past the east column, outside the GND via
    y_top = p1[1] - 0.35                       # D+ turns east 0.13 mm above pads 1 and 10
    y_back = cy + 0.75                            # D+ heads back south-west, 0.14 mm off pad 6
    dy = pad("P1", "a9")[1] - 64.5             # row a's height against the drawing of 2026-12-12 (-4.5 since 2026-12-13)
    yw, xs, y_open = 52.8, 27.6, 63.0 + dy     # run west, run south, where the pair opens for P1
    xc = 47.8                                  # the pair closes again on the run west, below and west of the part
    low = [(xc, yw), (xs + 0.3, yw), (xs, yw + 0.3), (xs, y_open)]
    # D- turns west straight from its way past the west column; D+ comes back south-west under pads 5 and 6
    dn = [(xn, s_n[1]), (xn, y_top - 0.3), (xw, y_top - 0.3 + xn - xw), (xw, yw - H - 0.15), (xw - 0.15, yw - H)]
    dn += offset(low, -H)
    dp = [(xp, s_p[1]), (xp, y_top - 0.15), (xp + 0.15, y_top), (49.75, y_top), (xe, y_top + xe - 49.75),
          (xe, y_back), (xe - (yw + H - y_back), yw + H)]
    dp += offset(low, H)
    # P1: D- to a9 (west, straight below), D+ to a8 (east) under the buzzer's pad 3, both from the north
    a9, a8 = pad("P1", "a9"), pad("P1", "a8")
    dp_end = [(xs + H, 63.35 + dy), (xs + H + 0.15, 63.5 + dy), (28.1, 63.5 + dy), (28.85, 64.25 + dy)]
    tail_p = plen([(xs + H, y_open)] + dp_end, None, a8)

    def dn_end(xd):
        return [(xs - H, 63.25 + dy), (xs - H - 0.15, 63.4 + dy), (xd + 0.15, 63.4 + dy), (xd, 63.55 + dy), (xd, 64.1 + dy)]
    lo, hi = 26.3, 27.0                         # D-'s turn down chosen so that both open ends are equally long
    for _ in range(40):
        xd = (lo + hi) / 2
        if plen([(xs - H, y_open)] + dn_end(xd), None, a9) < tail_p:
            hi = xd
        else:
            lo = xd
    dp, dn = route.clean(dp + dp_end), route.clean(dn + dn_end(xd))
    lp, ln = plen(dp, s_p, a8), plen(dn, s_n, a9)
    # D+ goes round the part and closes on the run west as the outer line: 2.9 mm longer. D- makes it up just
    # above the part, on its way south, with bumps to the west, 0.35 mm high: they stay east of x 47.9, the edge of this group's area
    piece = {"dp": ((xs + H, 54.0), (xs + H, 57.0)), "dn": ((xn, 38.4), (xn, 49.6))}
    dp = split(dp, (xs + H, yw + 0.3 + H * math.tan(math.pi / 8)), (xs + H, y_open), list(piece["dp"]))
    dn = split(dn, (xn, s_n[1]), (xn, y_top - 0.3), list(piece["dn"]))
    dp, dn = equal(dp, dn, lp, ln, piece, hmax=0.38)
    print(f"  ACC skew before the bumps {lp - ln:+.3f} mm", file=sys.stderr)
    plan.track("/ACC_USB_DP", "F.Cu", W90, dp)
    plan.track("/ACC_USB_DN", "F.Cu", W90, dn)
    # stubs: D+ into pad 1 at the branch, D- into pad 2
    plan.track("/ACC_USB_DP", "F.Cu", W90, [(xp, y_top - 0.15), (xp, p1[1] - 0.05)])
    plan.track("/ACC_USB_DN", "F.Cu", W90, [(xw, p2[1]), (p2[0] - 0.1, p2[1])])
    # GND: pads 3 and 8 joined under the body, one via east of pad 8
    g3, g8 = pad("D603", 3), pad("D603", 8)
    plan.track("GND", "F.Cu", PWR, [g3, g8, (49.98, g8[1])])
    plan.via("GND", 49.98, g8[1], *GVIA)
    # R609 (1M, DNP) on D+: 0.4 mm stub east of the line, GND via beyond it
    r1, r2 = pad("R609", 1), pad("R609", 2)
    plan.track("/ACC_USB_DP", "F.Cu", W90, [(xe, r1[1]), r1])
    plan.track("GND", "F.Cu", PWR, [r2, (52.3, r2[1])])
    plan.via("GND", 52.3, r2[1], *GVIA)
    return {"/ACC_USB_DP": plen(dp, s_p, a8), "/ACC_USB_DN": plen(dn, s_n, a9)}


def supply(pad, plan):
    """VDD_USBPHY (pin 51): 10 nF, 100 nF, 4.7 uF and the 0R link from 3V3 in a column below the pin."""
    p = pad("U1", 51)
    c214, c215, c216, r203 = pad("C214", 1), pad("C215", 1), pad("C216", 1), pad("R203", 2)
    plan.track("/p4-core/3V3_USBPHY", "F.Cu", PWR, [p, (p[0], r203[1]), r203])
    for q in (c214, c215, c216):
        plan.track("/p4-core/3V3_USBPHY", "F.Cu", PWR, [(p[0], q[1]), q])
    g4, g5, g6 = pad("C214", 2), pad("C215", 2), pad("C216", 2)
    v = (50.85, (g4[1] + g5[1]) / 2)
    plan.track("GND", "F.Cu", PWR, [g4, (g4[0] + 0.25, g4[1]), v])
    plan.track("GND", "F.Cu", PWR, [g5, (g5[0] + 0.25, g5[1]), v])
    plan.via("GND", *v, *GVIA)
    plan.track("GND", "F.Cu", PWR, [g6, (51.95, g6[1])])
    plan.via("GND", 51.95, g6[1], *GVIA)
    r1 = pad("R203", 1)
    plan.track("3V3", "F.Cu", PWR, [r1, (51.1, r1[1])])
    plan.via("3V3", 51.1, r1[1], 0.45, 0.2)


LENS = {}


def build(pad):
    plan = route.Plan()
    LENS.clear()
    LENS.update(usbc(pad, plan))
    LENS.update(acc(pad, plan))
    supply(pad, plan)
    for n, v in sorted(LENS.items()):
        print(f"  pin-to-pin {n:22s} {v:8.3f} mm {v / 0.0254:7.1f} mil", file=sys.stderr)
    return plan
