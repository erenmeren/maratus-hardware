"""Critical nets of the Core board: where their parts stand and how their tracks run.

`tools/pcb.py` reads this: PLACE joins its fixed positions and `build()` gives the tracks and vias that are put
on the board, locked, before the autorouter runs. The rules are those of docs/layout-brief.md (Espressif's
ESP32-P4 layout guide, PDF pages 23 to 28); `tools/check_layout.py` measures the result.

Stack-up: JLCPCB JLC06121H-3313, 6 layers, 1.2 mm, since 2026-12-13 (tools/pcb.py STACKUP; four layers,
JLC04121H-3313, before). Track geometry on the outer layers from JLCPCB's impedance calculator for a track on L1
over L2 of the four-layer build (docs/reference/jlcpcb_impedance_JLC04121H-3313.png): the six-layer build has the
same prepreg (3313, 0.0994 mm) between each outer layer and the plane under it. Nothing here runs on a plane layer.
"""
import collections
import math

import route
from route import bump, length, meander, offset, walk

W100, W90, W50, GAP = 0.1041, 0.1356, 0.1509, 0.1501    # 100 ohm pair, 90 ohm pair, 50 ohm single; gap of both pairs
# The same on the inner signal layer (L3 between L2 and L4), from JLCPCB's impedance calculator for JLC06121H-3313,
# read 2026-12-13 (docs/reference/jlcpcb_impedance_JLC06121H-3313.png, which also shows the outer figures above
# unchanged): 50 ohm single 0.1349 mm; 100 ohm pair 0.1082 mm at a gap of 0.1999 mm (0.0958 at 0.1501, 0.0993 at
# 0.16, 0.1171 at 0.2499, 0.1207 at 0.3); 90 ohm pair 0.1384 mm at 0.1999 mm (0.1242 at 0.1501).
W100_IN, W90_IN, W50_IN, GAP_IN = 0.1082, 0.1384, 0.1349, 0.1999
VIA, GVIA = (0.45, 0.2), (0.4, 0.2)                     # signal via, ground return via: diameter, drill
VIA_PITCH = 0.6                                         # two signal vias of a pair, centre to centre
# The inner layers: ground under F.Cu and on both sides of the inner signal layer; the 3V3 plane, with the VDD_HP
# area under the P4, under B.Cu.
GND_PLANES, INNER, SUPPLY = ("In1.Cu", "In3.Cu"), "In2.Cu", "In4.Cu"

# ref -> (x, y, rotation): parts of the critical nets, placed by hand. tools/pcb.py treats them as FIXED.
PLACE = {}

# Copper areas that belong to the critical routes: (layer, net, (x0, y0, x1, y1)), filled by `build()`.
# SUPPLY is the 3V3 plane: under a critical track on B.Cu it can be cut out and filled with GND, so that the track
# has a ground reference like those on F.Cu (no group does since the fast lines went to the inner layer).
ZONES = []
# B.Cu rectangles (x0, y0, x1, y1) where the autorouter may put no track and no via, filled by `build()`.
NO_B = []
# The same on the inner signal layer: beside the critical tracks that run there.
NO_IN = []


def mid(pad, ref, a, b):
    (ax, ay), (bx, by) = pad(ref, a), pad(ref, b)
    return ((ax + bx) / 2, (ay + by) / 2)


def coupled(plan, layer, width, centre, left, right, fix=None, gap=GAP):
    """A pair around `centre`: net `left` on the left of travel, `right` on the right (see route.offset).
    fix = (a, b, n): a corner of the pair makes its inner line shorter; that line gets n bumps between the centre
    line's points a and b, away from the other line, that make the two equally long. Returns both lengths."""
    pitch = width + gap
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


def change(plan, left, right, c, u, before=None, after=None):
    """A pair changes layer at c while it travels along the unit vector u: two vias side by side, VIA_PITCH apart,
    and the lines spread to them over 45-degree pieces. left, right: the nets on the left and on the right of
    travel (see route.offset). before, after = (layer, width, gap) of the pair on its way in and on its way out;
    without one of them that side is not drawn. Returns the centre points where the coupled pair ends before the
    vias and where it starts again after them."""
    n = (u[1], -u[0])
    at = lambda q, k, half: (q[0] + k * n[0] * half, q[1] + k * n[1] * half)
    ends = []
    for side, s in ((before, -1), (after, 1)):
        if side is None:
            ends.append(None)
            continue
        layer, width, gap = side
        d = (VIA_PITCH - width - gap) / 2
        q = (c[0] + s * u[0] * d, c[1] + s * u[1] * d)
        for net, k in ((left, 1), (right, -1)):
            plan.track(net, layer, width, [at(q, k, (width + gap) / 2), at(c, k, VIA_PITCH / 2)])
        ends.append(q)
    for net, k in ((left, 1), (right, -1)):
        plan.via(net, *at(c, k, VIA_PITCH / 2), *VIA)
    return ends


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
    add = {name: max(mean.values()) - v for name, v in mean.items()}
    plan = draw(add)
    print("  tuned to", f"{max(mean.values()):.3f} mm:", ", ".join(f"{name} +{v:.3f}" for name, v in add.items()))
    got = net_lengths(plan)
    worst = max(got[n] for nets in lines.values() for n in nets) - min(got[n] for nets in lines.values() for n in nets)
    assert worst < 0.05, f"lines differ by {worst:.3f} mm after tuning: {dict(got)}"
    return plan


def dsi(pad):
    """MIPI DSI, P4 (U1, bottom side) to the panel connector J2, an FH34SRJ with its opening to the north and its
    contact row on its south side (tools/pcb.py FIXED). Since 2026-12-13 (six layers) each lane leaves the P4 on
    F.Cu, goes down to the inner signal layer as soon as it has room for two vias and comes up again at J2's pads
    (Espressif's layout guide for boards of more than four layers).
    The P4's lanes are in the mirrored order of the panel's (D1, CLK, D0 against D0, CLK, D1), which one layer cannot
    untangle. So: the clock runs straight to its pads from the north and comes up under the connector's body; D0
    and D1 pass under the east half of J2 on a diagonal, turn back west and come up south of their pads, which
    also gives them the right polarity; D1 crosses the clock once, on F.Cu over the clock's inner track, the ground
    plane In1 between the two.
    Between the P4's pad row and y 32 the lanes are shut in by FLASH_D in the west and VDD_MIPI in the east: the
    clock goes down first (5 mm from its pads), D0 after its neighbour VDD_MIPI has ended (6.5 mm), D1 after it has
    crossed the clock (7.6 mm). All three are tuned to the length of D0, the longest.
    Ground vias: two at each change of layer, none further than 1.0 mm from a signal via; J2's ground pads between
    the lanes (5, 8, 11) have a via north and a via south of the pad, those west of D0 (1, 2) one south of them."""
    F, I = ("F.Cu", W100, GAP), (INNER, W100_IN, GAP_IN)
    S, N = (0.0, 1.0), (0.0, -1.0)
    y_pad = pad("J2", 3)[1]
    y_up = y_pad + 0.82                 # vias south of the contact row: 0.19 mm from the pads' ends
    lane_n, lane_s = y_up + 0.75, y_up + 1.5        # the two lanes south of them, 0.33 mm apart
    x_in, x_out = 43.25, 43.90          # down towards J2's east end
    k_in = 89.5                         # x + y of D1's diagonal under J2's east half: 0.37 mm from the long group's via
    k_out = k_in + 0.75 * math.sqrt(2)  # at (42.15, 46.25), 0.58 mm from the lcd group's at (39.25, 48.85); D0 0.75 mm on
    c = 0.2                             # chamfer of the turns
    s0, e0 = mid(pad, "U1", 39, 40), mid(pad, "J2", 3, 4)
    s1, e1 = mid(pad, "U1", 35, 36), mid(pad, "J2", 9, 10)
    sc, ec = mid(pad, "U1", 37, 38), mid(pad, "J2", 6, 7)
    x_hop = s1[0] - 0.7                 # D1 steps 0.7 mm west: the clock's vias fit between it and D0
    v0, v1, vc = (s0[0] - 0.45, 33.1), (x_hop, 34.2), (sc[0] - 0.3, 31.4)       # where the lanes go down
    y_clk = y_pad - 1.13                # the clock's vias north of its pads, between the vias of pads 5 and 8

    def draw(extra):
        plan = route.Plan()
        # D0: P west, N east at the P4 (heading south, left of travel is east). Its two right turns at J2 make the
        # west line 1.0 mm shorter: four bumps towards the west, north of the bend to the lane.
        a, b = change(plan, "/DSI_D0_N", "/DSI_D0_P", v0, S, F, I)
        coupled(plan, "F.Cu", W100, walk([s0, (s0[0], 32.4), (v0[0], 32.4 + s0[0] - v0[0])]) + [a], "/DSI_D0_N", "/DSI_D0_P")
        r, _ = change(plan, "/DSI_D0_N", "/DSI_D0_P", (e0[0], y_up), N, I)
        f0, f1 = (v0[0], 33.3), (v0[0], 36.9)
        d0 = walk([b, f0, f1, (x_out, f1[1] + v0[0] - x_out), (x_out, k_out - x_out), (k_out - lane_s, lane_s), (e0[0] + c, lane_s),
                   (e0[0], lane_s - c), r])
        coupled(plan, INNER, W100_IN, d0, "/DSI_D0_N", "/DSI_D0_P", fix=(f0, f1, 4), gap=GAP_IN)
        # D1: P west, N east. On F.Cu across the clock's inner track, then down; the inner lane round J2's east end.
        a, b = change(plan, "/DSI_D1_N", "/DSI_D1_P", v1, S, F, I)
        coupled(plan, "F.Cu", W100, walk([s1, (s1[0], 29.4), (x_hop, 30.1)]) + [a], "/DSI_D1_N", "/DSI_D1_P")
        r, _ = change(plan, "/DSI_D1_N", "/DSI_D1_P", (e1[0], y_up), N, I)
        m0, m1, f1 = (x_in, 36.9), (x_in, 41.2), (x_in, 44.9)
        low = walk([b, (x_hop, 36.2), (x_in, 36.2 + x_in - x_hop)] + meander(m0, m1, extra["D1"], -1, amp=1.8)
                   + [f1, (x_in, k_in - x_in), (k_in - lane_n, lane_n), (e1[0] + c, lane_n), (e1[0], lane_n - c), r])
        coupled(plan, INNER, W100_IN, low, "/DSI_D1_N", "/DSI_D1_P", fix=(m1, f1, 4), gap=GAP_IN)
        # clock: N west, P east. Down beside the P4, south-west under D1, west, then down to its pads with its
        # meander west of the run, north of the tail's stiffener. The step at x 40.5 keeps it 0.33 mm from the long
        # group's via at (37.95, 37.3).
        a, b = change(plan, "/DSI_CLK_P", "/DSI_CLK_N", vc, S, F, I)
        coupled(plan, "F.Cu", W100, walk([sc, (sc[0], 30.65), (vc[0], 30.65 + sc[0] - vc[0])]) + [a], "/DSI_CLK_P", "/DSI_CLK_N")
        r, _ = change(plan, "/DSI_CLK_P", "/DSI_CLK_N", (ec[0], y_clk), S, I)
        k = (b[0], b[1] + 0.2)
        clk = walk([b, k, (40.5, k[1] + k[0] - 40.5), (40.5, 35.8), (38.3, 38.0), (ec[0] + 1.5, 38.0)]
                   + meander((ec[0], 39.5), (ec[0], 45.5), extra["CLK"], -1) + [r])
        coupled(plan, INNER, W100_IN, clk, "/DSI_CLK_P", "/DSI_CLK_N", gap=GAP_IN)
        # from the vias at J2 to the pads: 0.6 mm to 0.5 mm apart
        for nets, pins, x, y in ((("/DSI_D0_N", "/DSI_D0_P"), (3, 4), e0[0], y_up), (("/DSI_D1_N", "/DSI_D1_P"), (9, 10), e1[0], y_up),
                                 (("/DSI_CLK_N", "/DSI_CLK_P"), (6, 7), ec[0], y_clk)):
            for net, n, k in zip(nets, pins, (-1, 1)):
                plan.track(net, "F.Cu", W100, [(x + k * VIA_PITCH / 2, y), pad("J2", n)])
        # ground vias at the P4's end: west and south of the clock's vias, both sides of D1's and of D0's
        for x, y in ((vc[0] - 0.45, vc[1] - 0.95), (vc[0] + 0.35, vc[1] + 0.8), (v1[0] - 0.65, v1[1] + 0.75), (v1[0] + 0.8, v1[1] + 0.4),
                     (v0[0] + 0.6, v0[1] + 0.45)):
            plan.via("GND", x, y, *GVIA)
        # J2's ground pads between and beside the lanes: a via 1.5 mm north of the pad, under the connector's body
        # (the clock's vias stand between two of them), and one south of it beside the vias of D0 and D1
        for n, dx in ((5, 0.2), (8, -0.2), (11, 0.2)):
            x, y = pad("J2", n)
            plan.track("GND", "F.Cu", 0.2, [(x, y), (x, y - 1.5)])
            plan.via("GND", x, y - 1.5, *GVIA)
            plan.track("GND", "F.Cu", 0.2, [(x, y), (x, y + 0.45), (x + dx, y_up + 0.15)])
            plan.via("GND", x + dx, y_up + 0.15, *GVIA)
        g = (mid(pad, "J2", 1, 2)[0], y_pad + 1.02)
        for n in (1, 2):
            x, y = pad("J2", n)
            plan.track("GND", "F.Cu", 0.2, [(x, y), (x, y + 0.4), g])
        plan.via("GND", *g, *GVIA)
        return plan

    return equalised(draw, {"D0": ("/DSI_D0_P", "/DSI_D0_N"), "D1": ("/DSI_D1_P", "/DSI_D1_N"), "CLK": ("/DSI_CLK_P", "/DSI_CLK_N")})


GROUPS = {"dsi": dsi}      # name -> function(pad) -> route.Plan
MODULES = {}                # name -> module of tools/crit with PLACE, ZONES, NO_B, build(pad)


def build(pad, groups=()):
    """pad(ref, number) -> (x, y) of a pad centre on the placed board. Returns the route.Plan of all groups."""
    ZONES.clear()
    NO_B.clear()
    NO_IN.clear()
    plan = route.Plan()
    for name in groups or GROUPS:
        part = GROUPS[name](pad)
        plan.tracks += part.tracks
        plan.vias += part.vias
        if name in MODULES:
            ZONES.extend(MODULES[name].ZONES)
            NO_B.extend(getattr(MODULES[name], "NO_B", []))
            NO_IN.extend(getattr(MODULES[name], "NO_IN", []))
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
# (ref, pad number) of pads that hold a via of their own net: no thermal spokes to a pour (tools/pcb.py cmd_import).
VIA_IN_PAD = [item for _mod in MODULES.values() for item in getattr(_mod, "VIA_IN_PAD", [])]
