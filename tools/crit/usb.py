"""USB group: both USB pairs of the P4, on F.Cu only, 90 ohm (W90, GAP), no signal via.

USB-C port: U1.52 (D-) / U1.53 (D+) -> R702 / R701 (22R, next to the P4) -> down x = 53.0 -> D701 (USBLC6-2SC6,
lines straight through its two outer columns: D- pins 3-4 west, D+ pins 1-6 east) -> east, south -> J1 B7 / B6.
J1's A6-B6 and B7-A7 joins are drawn here exactly as tools/pcb.py bridge_usb() draws them (Plan.apply and
bridge_usb() both skip a track that is already there), so that the harness board is joined to A6 / A7.

Accessory port: U1.49 (D-) / U1.50 (D+) -> south along x = 48.5 -> D603 (TPD4E05U06) at the foot of that run:
the pair opens round the part, D- passes its west column with a stub into pad 2, D+ touches pad 1 at the north end
and goes round the east column; pads 3 and 8 (GND) are joined under the body and go to one GND via east of pad 8;
the pair closes again on the run west under J2 along y = 52.9 -> south between the buzzer's pads at x = 27.6 ->
P1 a9 / a8.
D603 stands at the last spot of the pair before the display-tail strip (no part in x 30.25..43.75 from y 52.5,
none under the buzzer; between J2 and D102 the run west has 0.97 mm, too little for the part): TI asks for the
TVS "as close to the connector as possible" (docs/reference/tpd4e05u06.pdf, section 7.4.1, p.16). Line capacitance
0.5 pF typical (DQA, p.7, section 5.4), under the 1 pF Espressif asks for.
"""
import math
import sys

import route  # noqa: E402
from critical import GAP, GVIA, W90  # noqa: E402
from route import bump, length, offset  # noqa: E402

H = (W90 + GAP) / 2          # half pitch of the 90 ohm pair
PWR = 0.2                    # supply track: the widest that enters the P4's 0.2 mm pads

D603_C = (49.028, 51.6)      # pad 1 (D+) at x 48.643; as far south as D102 allows (courtyards 0.26 mm apart)
D701_C = (53.0, 59.6)
R701_X = 53.006              # makes USBC_DP (pin 53 to R701) as long as USBC_DN (pin 52 to R702)

PLACE = {
    "R701": (R701_X, 26.35, 180), "R702": (51.9, 27.5, 180),
    "C214": (49.85, 27.85, 0), "C215": (49.85, 28.97, 0), "C216": (50.4, 30.37, 0), "R203": (50.0, 31.77, 180),
    "D603": (D603_C[0], D603_C[1], 0), "R609": (51.3, D603_C[1], 0),
    "D701": (D701_C[0], D701_C[1], -90),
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

    # resistors to J1
    x, (cx, cy) = 53.0, D701_C
    yf = 56.9                                  # the pair opens here for D701's columns (x 52.05 / 53.95)
    r1, r2 = pad("R701", 1), pad("R702", 1)
    p_c, n_c = pad("D701", 1)[0], pad("D701", 3)[0]
    ye = 61.857                                # centre of the run east under D701
    xs = 57.0                                  # centre of the run south to J1, between B7 and B6
    dp = [r1, (r1[0], 26.5), (x + H, 26.5 + r1[0] - x - H), (x + H, yf), (p_c, yf + p_c - x - H),
          (p_c, ye - H - 0.15), (p_c + 0.15, ye - H)]
    dn = [r2, (x - H, r2[1] + x - H - r2[0]), (x - H, yf), (n_c, yf + x - H - n_c),
          (n_c, ye + H - 0.15), (n_c + 0.15, ye + H)]
    turn = [(p_c + 0.3, ye), (xs - 0.5, ye), (xs, ye + 0.5), (xs, 64.3)]
    dp += offset(turn, H)
    dn += offset(turn, -H)
    b6, b7 = pad("J1", "B6"), pad("J1", "B7")
    dp += [(b6[0], 64.3 + b6[0] - xs - H), (b6[0], 65.5)]
    dn += [(b7[0], 64.3 + xs - H - b7[0]), (b7[0], b7[1] - 0.655)]   # ends on the start of the B7-A7 join, not in B7
    dp, dn = route.clean(dp), route.clean(dn)
    # J1's joins, as tools/pcb.py bridge_usb(): D+ B6-A6 below the row, D- B7-A7 above it, 0.1 mm
    a6, a7 = pad("J1", "A6"), pad("J1", "A7")
    y = b6[1]
    br_p = [b6, (b6[0], y + 0.655), (b6[0] - 0.18, y + 0.835), (a6[0] + 0.18, y + 0.835), (a6[0], y + 0.655), a6]
    br_n = [b7, (b7[0], y - 0.655), (b7[0] + 0.18, y - 0.835), (a7[0] - 0.18, y - 0.835), (a7[0], y - 0.655), a7]
    lp = plen(dp, None, b6) + length(br_p)
    ln = length(dn) + length(br_n[1:])
    piece = {"dp": ((x + H, 34.0), (x + H, 46.0)), "dn": ((x - H, 34.0), (x - H, 46.0))}
    dp = split(dp, (x + H, 26.5 + r1[0] - x - H), (x + H, yf), [piece["dp"][0], piece["dp"][1]])
    dn = split(dn, (x - H, r2[1] + x - H - r2[0]), (x - H, yf), [piece["dn"][0], piece["dn"][1]])
    dp, dn = equal(dp, dn, lp, ln, piece)
    plan.track("/USBC_CONN_DP", "F.Cu", W90, dp)
    plan.track("/USBC_CONN_DN", "F.Cu", W90, dn)
    plan.track("/USBC_CONN_DP", "F.Cu", 0.1, br_p)
    plan.track("/USBC_CONN_DN", "F.Cu", 0.1, br_n)
    lens["/USBC_CONN_DP"] = plen(dp, None, b6) + length(br_p)
    lens["/USBC_CONN_DN"] = length(dn) + length(br_n[1:])
    # D701: GND pin 2 to a via in the opening above it, VBUS pin 5 to a via under the body (B.Cu side)
    g2, v5 = pad("D701", 2), pad("D701", 5)
    plan.track("GND", "F.Cu", PWR, [g2, (cx, 57.35)])
    plan.via("GND", cx, 57.35, *GVIA)
    # VBUS pin 5 is joined by the power group on F.Cu: a via under the body would stand over the Ethernet pairs on B.Cu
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
    yw, xs, y_open = 52.9, 27.6, 63.0          # run west, run south, where the pair opens for P1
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
    dp_end = [(xs + H, 63.35), (xs + H + 0.15, 63.5), (28.1, 63.5), (28.85, 64.25)]
    tail_p = plen([(xs + H, y_open)] + dp_end, None, a8)

    def dn_end(xd):
        return [(xs - H, 63.25), (xs - H - 0.15, 63.4), (xd + 0.15, 63.4), (xd, 63.55), (xd, 64.1)]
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
    piece = {"dp": ((xs + H, 56.8), (xs + H, 60.2)), "dn": ((xn, 38.4), (xn, 49.6))}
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
