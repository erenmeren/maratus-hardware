"""Critical nets of the Core board: where their parts stand and how their tracks run.

`tools/pcb.py` reads this: PLACE joins its fixed positions and `build()` gives the tracks and vias that are put
on the board, locked, before the autorouter runs. The rules are those of docs/layout-brief.md (Espressif's
ESP32-P4 layout guide, PDF pages 23 to 28); `tools/check_layout.py` measures the result.

Stack-up: JLCPCB JLC04121H-3313, 4 layers, 1.2 mm (finished 1.16 mm +/-10 %). Track geometry from JLCPCB's
impedance calculator for a track on L1 over L2 (docs/reference/jlcpcb_impedance_JLC04121H-3313.png); the stack is
symmetric, so the same holds on L4 over L3. Nothing here runs on In1.Cu or In2.Cu.
"""
import collections
import math

import route
from route import bump, length, meander, offset, walk

W100, W90, W50, GAP = 0.1041, 0.1356, 0.1509, 0.1501    # 100 ohm pair, 90 ohm pair, 50 ohm single; gap of both pairs
VIA, GVIA = (0.45, 0.2), (0.4, 0.2)                     # signal via, ground return via: diameter, drill
VIA_PITCH = 0.6                                         # two signal vias of a pair, centre to centre

# ref -> (x, y, rotation): parts of the critical nets, placed by hand. tools/pcb.py treats them as FIXED.
PLACE = {}

# Copper areas that belong to the critical routes: (layer, net, (x0, y0, x1, y1)), filled by `build()`.
# In2.Cu is the 3V3 plane: under a critical track on B.Cu it is cut out and filled with GND, so that the track has
# a ground reference like those on F.Cu.
ZONES = []
# B.Cu rectangles (x0, y0, x1, y1) where the autorouter may put no track and no via, filled by `build()`.
NO_B = []


def mid(pad, ref, a, b):
    (ax, ay), (bx, by) = pad(ref, a), pad(ref, b)
    return ((ax + bx) / 2, (ay + by) / 2)


def coupled(plan, layer, width, centre, left, right, fix=None):
    """A pair around `centre`: net `left` on the left of travel, `right` on the right (see route.offset).
    fix = (a, b, n): a corner of the pair makes its inner line shorter; that line gets n bumps between the centre
    line's points a and b, away from the other line, that make the two equally long. Returns both lengths."""
    pitch = width + GAP
    lines = {left: offset(centre, pitch / 2), right: offset(centre, -pitch / 2)}
    if fix:
        a, b, n = fix
        i = next(k for k, q in enumerate(centre[:-1]) if math.dist(q, a) < 1e-6 and math.dist(centre[k + 1], b) < 1e-6)
        short = min(lines, key=lambda net: length(lines[net]))
        side = 1 if short == left else -1
        pts, each = lines[short], abs(length(lines[left]) - length(lines[right])) / n
        s, e = pts[i], pts[i + 1]
        cuts = [(s[0] + (e[0] - s[0]) * k / n, s[1] + (e[1] - s[1]) * k / n) for k in range(n + 1)]
        lines[short] = pts[:i] + [q for u, v in zip(cuts, cuts[1:]) for q in bump(u, v, each, side, 0.25)] + pts[i + 2:]
    for net, pts in lines.items():
        plan.track(net, layer, width, pts)
    return {net: length(pts) for net, pts in lines.items()}


def hop(plan, nets, width, x, y_down, y_up, side_vias=VIA_PITCH):
    """A pair that runs south on F.Cu along x dives to B.Cu at y_down and comes back at y_up: two vias side by
    side, the tracks spread to them over 45-degree pieces. nets = (west net, east net). Returns the centre points
    where the coupled pair ends above and starts again below."""
    pitch, d = width + GAP, (side_vias - (width + GAP)) / 2
    for net, s in zip(nets, (-1, 1)):
        xt, xv = x + s * pitch / 2, x + s * side_vias / 2
        plan.track(net, "F.Cu", width, [(xt, y_down - d - 0.2), (xt, y_down - d), (xv, y_down)])
        plan.track(net, "B.Cu", width, [(xv, y_down), (xv, y_up)])
        plan.track(net, "F.Cu", width, [(xv, y_up), (xt, y_up + d), (xt, y_up + d + 0.2)])
        plan.via(net, xv, y_down, *VIA)
        plan.via(net, xv, y_up, *VIA)
    return (x, y_down - d - 0.2), (x, y_up + d + 0.2)


def net_lengths(plan):
    out = collections.defaultdict(float)
    for net, _, _, pts in plan.tracks:
        out[net] += length(pts)
    return out


def equalised(draw, lines):
    """draw(extra) -> the Plan of a group, in which line `name` is made longer by extra[name] (a meander).
    lines = {name: its nets}. Draws twice: plain, then with the extras that bring every line to the longest one."""
    have = net_lengths(draw(collections.defaultdict(float)))
    mean = {name: sum(have[n] for n in nets) / len(nets) for name, nets in lines.items()}
    plan = draw({name: max(mean.values()) - v for name, v in mean.items()})
    got = net_lengths(plan)
    worst = max(got[n] for nets in lines.values() for n in nets) - min(got[n] for nets in lines.values() for n in nets)
    assert worst < 0.05, f"lines differ by {worst:.3f} mm after tuning: {dict(got)}"
    return plan


def dsi(pad):
    """MIPI DSI, P4 (U1, bottom side) to the panel connector J2. Since 2026-12-12 J2 is an FH34SRJ with its opening
    to the north and its contact row on its south side (tools/pcb.py FIXED). The P4's lanes are in the mirrored
    order of the panel's (D1, CLK, D0 against D0, CLK, D1), which one layer cannot untangle. So: the clock runs
    straight to its pads from the north, under the connector's body; D0 and D1 go round the east end of J2 and
    enter their pads from the south, which also gives them the right polarity; D1 crosses the clock once, on B.Cu.
    All three are tuned to the length of D0, the longest. The lanes south of the contact row close off J2's other
    pads from that side: their tracks come from the north under the body, and the ground pads between the lanes
    (5, 8, 11) get a via each north of the pad, those west of D0 (1, 2) one south of them."""
    w, p = W100, W100 + GAP
    y_pad = pad("J2", 3)[1]
    lane_n, lane_s = y_pad + 0.77, y_pad + 1.37     # south of the contact row: 0.19 mm from the pads, 0.6 mm apart
    x_in, x_out = 43.30, 43.90          # down past J2's east end: 0.17 mm from its mounting pad
    c = 0.2                             # chamfer of the turns into the pads: the pads are only 0.77 mm away
    s0, e0 = mid(pad, "U1", 39, 40), mid(pad, "J2", 3, 4)
    s1, e1 = mid(pad, "U1", 35, 36), mid(pad, "J2", 9, 10)
    sc, ec = mid(pad, "U1", 37, 38), mid(pad, "J2", 6, 7)
    x_hop, y_dn, y_up = s1[0] - 0.7, 33.35, 35.45   # D1 steps 0.7 mm west: a ground via fits between its vias and the clock

    def draw(extra):
        plan = route.Plan()
        # D0: P west, N east at the P4 (heading south, left of travel is east). Its two right turns at J2 make the
        # west line 0.4 mm shorter: two bumps towards the west, where the clock has left.
        d0 = walk([s0, (s0[0], 33.3), (s0[0], 36.5), (x_out, 36.5 + s0[0] - x_out), (x_out, lane_s - c), (x_out - c, lane_s),
                   (e0[0] + c, lane_s), (e0[0], lane_s - c), e0])
        coupled(plan, "F.Cu", w, d0, "/DSI_D0_N", "/DSI_D0_P", fix=((s0[0], 33.3), (s0[0], 36.5), 2))
        # D1: P west, N east. Down to the hop under the clock, then the inner lane round J2's east end.
        a, b = hop(plan, ("/DSI_D1_P", "/DSI_D1_N"), w, x_hop, y_dn, y_up)
        coupled(plan, "F.Cu", w, walk([s1, (s1[0], 29.4), (x_hop, 30.1), a]), "/DSI_D1_N", "/DSI_D1_P")
        m0, m1, f1 = (x_in, 36.9), (x_in, 41.2), (x_in, 44.6)
        low = walk([b, (x_hop, 36.2), (x_in, 36.2 + x_in - x_hop)] + meander(m0, m1, extra["D1"], -1, amp=1.8)
                   + [f1, (x_in, lane_n - c), (x_in - c, lane_n), (e1[0] + c, lane_n), (e1[0], lane_n - c), e1])
        coupled(plan, "F.Cu", w, low, "/DSI_D1_N", "/DSI_D1_P", fix=(m1, f1, 2))
        for x, y in ((x_hop - 1.0, y_dn), (x_hop + 0.85, y_dn - 0.75), (x_hop + 0.85, y_up), (x_hop - 0.9, y_up + 0.65)):
            plan.via("GND", x, y, *GVIA)
        # clock: N west, P east. Straight down, across D1's hop on a diagonal, west, then down into its pads with
        # its meander west of the run, north of the tail's stiffener.
        clk = walk([sc, (sc[0], 33.0), (39.3, 38.0), (ec[0] + 1.5, 38.0)]
                   + meander((ec[0], 39.5), (ec[0], 46.3), extra["CLK"], -1) + [ec])
        coupled(plan, "F.Cu", w, clk, "/DSI_CLK_P", "/DSI_CLK_N")
        # J2's ground pads between and beside the lanes. The vias 1.5 mm north of the pads: the long group's
        # USBC_CC2_SENSE crosses under J2 on B.Cu on a diagonal through (35.75, 49.1).
        for n in (5, 8, 11):
            x, y = pad("J2", n)
            plan.track("GND", "F.Cu", 0.2, [(x, y), (x, y - 1.5)])
            plan.via("GND", x, y - 1.5, *GVIA)
        g = (mid(pad, "J2", 1, 2)[0], y_pad + 1.02)
        for n in (1, 2):
            x, y = pad("J2", n)
            plan.track("GND", "F.Cu", 0.2, [(x, y), (x, y + 0.4), g])
        plan.via("GND", *g, *GVIA)
        return plan

    ZONES.append(("In2.Cu", "GND", (x_hop - 1.4, y_dn - 1.2, x_hop + 1.25, y_up + 1.1)))
    return equalised(draw, {"D0": ("/DSI_D0_P", "/DSI_D0_N"), "D1": ("/DSI_D1_P", "/DSI_D1_N"), "CLK": ("/DSI_CLK_P", "/DSI_CLK_N")})


GROUPS = {"dsi": dsi}      # name -> function(pad) -> route.Plan
MODULES = {}                # name -> module of tools/crit with PLACE, ZONES, NO_B, build(pad)


def build(pad, groups=()):
    """pad(ref, number) -> (x, y) of a pad centre on the placed board. Returns the route.Plan of all groups."""
    ZONES.clear()
    NO_B.clear()
    plan = route.Plan()
    for name in groups or GROUPS:
        part = GROUPS[name](pad)
        plan.tracks += part.tracks
        plan.vias += part.vias
        if name in MODULES:
            ZONES.extend(MODULES[name].ZONES)
            NO_B.extend(getattr(MODULES[name], "NO_B", []))
    return plan


# The other groups, each drawn and checked on its own (2026-11-30): SDIO and the 40 MHz crystal (north), the P4's
# core converter (dcdc), RMII and the Ethernet pairs (eth), both USB pairs (usb), the 5 V input path and the 3.3 V
# converter (power); since 2026-12-12 the panel's supply and control lines at J2 (lcd). Imported last: they use the
# helpers and constants above.
from crit import dcdc, eth, lcd, long, north, p4, power, usb  # noqa: E402

for _mod in (north, dcdc, eth, usb, power, p4, long, lcd):
    _name = _mod.__name__.split(".")[-1]
    MODULES[_name], GROUPS[_name] = _mod, _mod.build
    PLACE.update(_mod.PLACE)
# F.Cu rectangles (x0, y0, x1, y1) where the placer puts no part and the autorouter no track: the groups' own tracks
# lie inside, so this is not a rule area on the board (tools/pcb.py: KEEPOUT, tune_dsn).
NO_F = [box for _mod in MODULES.values() for box in getattr(_mod, "NO_F", [])]
