"""Critical nets of the Core board: where their parts stand and how their tracks run.

`tools/pcb.py` reads this: PLACE joins its fixed positions and `build()` gives the tracks and vias that are put
on the board, locked, before the autorouter runs. The rules are those of docs/layout-brief.md (Espressif's
ESP32-P4 layout guide, PDF pages 23 to 28); `tools/check_layout.py` measures the result.

Stack-up: JLCPCB JLC06121H-3313, 6 layers, 1.2 mm (tools/pcb.py STACKUP). Track geometry on the outer layers from
JLCPCB's impedance calculator for a track on L1 over L2 of the four-layer JLC04121H-3313
(docs/reference/jlcpcb_impedance_JLC04121H-3313.png): the six-layer build has the
same prepreg (3313, 0.0994 mm) between each outer layer and the plane under it. Nothing here runs on a plane layer.
"""
import collections
import math

import route
from route import bump, length, offset

W100, W90, W50, GAP = 0.1041, 0.1356, 0.1509, 0.1501    # 100 ohm pair, 90 ohm pair, 50 ohm single; gap of both pairs
# The same on the inner signal layer (L3 between L2 and L4), from JLCPCB's impedance calculator for JLC06121H-3313,
# read 2026-12-13 (docs/reference/jlcpcb_impedance_JLC06121H-3313.png, which also shows the outer figures
# above): 50 ohm single 0.1349 mm; 100 ohm pair 0.1082 mm at a gap of 0.1999 mm (0.0958 at 0.1501, 0.0993 at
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
# has a ground reference like those on F.Cu (no group does).
ZONES = []
# B.Cu rectangles (x0, y0, x1, y1) where the autorouter may put no track and no via, filled by `build()`.
NO_B = []
# The same on the inner signal layer: beside the critical tracks that run there.
NO_IN = []
# (layer, (x0, y0, x1, y1)): no track there, vias allowed (under a crystal, whose own ground vias stand inside).
NO_TRACK = []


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


GROUPS = {}                 # name -> function(pad) -> route.Plan
MODULES = {}                # name -> module of tools/crit with PLACE, ZONES, NO_B, build(pad)


def build(pad, groups=()):
    """pad(ref, number) -> (x, y) of a pad centre on the placed board. Returns the route.Plan of all groups."""
    ZONES.clear()
    NO_B.clear()
    NO_IN.clear()
    NO_TRACK.clear()
    plan = route.Plan()
    for name in groups or GROUPS:
        part = GROUPS[name](pad)
        plan.tracks += part.tracks
        plan.vias += part.vias
        if name in MODULES:
            ZONES.extend(MODULES[name].ZONES)
            NO_B.extend(getattr(MODULES[name], "NO_B", []))
            NO_IN.extend(getattr(MODULES[name], "NO_IN", []))
            NO_TRACK.extend(getattr(MODULES[name], "NO_TRACK", []))
    return plan


# The groups, each a module of tools/crit, drawn and checked on its own (tools/groupdev.py): the P4 with its ring (p4,
# from tools/ring.py), DSI (dsi), SDIO and the C5's lines (north), RMII, the PHY and the Ethernet pairs (eth), both
# USB pairs (usb), the 5 V path and the 3.3 V converter (power), the panel's lines and the backlight (lcd), the slow
# lines that cross the board (long). Imported last: they use the helpers and constants above.
from crit import dsi, eth, flash, lcd, long, north, p4, power, usb  # noqa: E402

for _mod in (p4, flash, dsi, north, eth, usb, power, lcd, long):
    _name = _mod.__name__.split(".")[-1]
    MODULES[_name], GROUPS[_name] = _mod, _mod.build
    PLACE.update(_mod.PLACE)
# F.Cu rectangles (x0, y0, x1, y1) where the placer puts no part and the autorouter no track: the groups' own tracks
# lie inside, so this is not a rule area on the board (tools/pcb.py: KEEPOUT, tune_dsn).
NO_F = [box for _mod in MODULES.values() for box in getattr(_mod, "NO_F", [])]
# (ref, pad number) of pads that hold a via of their own net: no thermal spokes to a pour (tools/pcb.py cmd_import).
VIA_IN_PAD = [item for _mod in MODULES.values() for item in getattr(_mod, "VIA_IN_PAD", [])]
# Rectangles where the autorouter may put no via: copper of a plane layer that it does not see (tools/pcb.py tune_dsn).
NO_VIA = [box for _mod in MODULES.values() for box in getattr(_mod, "NO_VIA", [])]
# (layer, (x0, y0, x1, y1)): no plane or pour copper there; tracks and vias may stand inside (a via that must not join the
# plane it passes: tools/pcb.py critical_areas).
NO_POUR = [item for _mod in MODULES.values() for item in getattr(_mod, "NO_POUR", [])]
