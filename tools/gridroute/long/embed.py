"""python3 embed.py BOARD ROUTES.json: writes tools/crit/long.py from the routes found on BOARD (the placed board
without them): ROUTED (tracks and vias by job name), ENDS (pads the routes start or end in, with their centres, checked
in build()) and PLACE: every part a route ends on or passes within 0.3 mm of, and every part whose courtyard with the
placer's margin (0.3, 0.5 for parts of more than 8 pads) meets the placer's keep-out round the new F.Cu tracks and vias
(route.Plan.keepouts), at its place on BOARD; parts that are fixed already are left out."""
import json, math, pathlib, sys
sys.path.insert(0, "../../../tools")
import pcbnew
import pcb, route
from islands import seg_dist

MM = pcbnew.ToMM
LONG = pathlib.Path("../../../tools/crit/long.py")
b = pcbnew.LoadBoard(sys.argv[1])
R = {k: v for k, v in json.load(open(sys.argv[2])).items() if "fail" not in v} if sys.argv[2] != "-" else {}
plan = route.Plan()
for v in R.values():
    for net, lay, w, pts in v["tracks"]:
        plan.track(net, lay, w, [tuple(p) for p in pts])
    for net, x, y in v["vias"]:
        plan.via(net, x, y, 0.4, 0.2)
segs = list(plan.segments())
keep = plan.keepouts()
# parts fixed by pcb.py or by the other groups (critical.PLACE without this group's own entries)
text = LONG.read_text()
import critical  # noqa: E402
from crit import long as mine  # noqa: E402
XTAL = {"Y2", "R503", "R504", "R505", "C507", "C508"}
others = {r for r in critical.PLACE if r not in mine.PLACE} | set(pcb.FIXED)


def pad_dist(p, a, c, lay):
    """Edge distance from a pad to a track centre line (bounding box of the pad)."""
    bb = p.GetBoundingBox()
    x0, y0, x1, y1 = MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom())
    n = max(2, int(math.dist(a, c) / 0.05))
    best = 9e9
    for k in range(n + 1):
        q = (a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n)
        best = min(best, math.hypot(max(x0 - q[0], q[0] - x1, 0), max(y0 - q[1], q[1] - y1, 0)))
    return best


place, ends, why = {}, {}, {}
for fp in b.GetFootprints():
    ref = fp.GetReference()
    pos = (round(MM(fp.GetPosition().x), 4), round(MM(fp.GetPosition().y), 4), round(fp.GetOrientationDegrees()) % 360)
    yard = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    m = 0.5 if len(fp.Pads()) > 8 else 0.3
    if yard.GetWidth() > 0:
        Y = (MM(yard.GetLeft()) - m, MM(yard.GetTop()) - m, MM(yard.GetRight()) + m, MM(yard.GetBottom()) + m)
        if any(k[0] < Y[2] and k[2] > Y[0] and k[1] < Y[3] and k[3] > Y[1] for k in keep):
            why.setdefault(ref, "keep-out")
    for p in fp.Pads():
        for net, lay, w, a, c in segs:
            on = p.IsOnLayer(b.GetLayerID(lay))
            if not on:
                continue
            d = pad_dist(p, a, c, lay) - w / 2
            if p.GetNetname() == net and d <= 0:
                ends[(ref, p.GetNumber())] = (round(MM(p.GetPosition().x), 4), round(MM(p.GetPosition().y), 4))
                why[ref] = "end"
            elif d < 0.3:
                why.setdefault(ref, "near")
        for net, x, y, dia, drill in plan.vias:
            bb = p.GetBoundingBox()
            d = math.hypot(max(MM(bb.GetLeft()) - x, x - MM(bb.GetRight()), 0), max(MM(bb.GetTop()) - y, y - MM(bb.GetBottom()), 0)) - dia / 2
            if d < 0.3 and (p.IsOnLayer(pcbnew.F_Cu) or p.IsOnLayer(pcbnew.B_Cu)):
                why.setdefault(ref, "near")
    if ref in why and ref not in others:
        place[ref] = pos
print(len(place), "parts to PLACE;", len([r for r in why if r in others]), "touched parts fixed already")
for r in sorted(place):
    print(f"  {r:6s} {place[r]} {why[r]}")

XB = open("../../../out/critdev/long/xtal_block.py").read()
lines = ['"""Group long: the long, slow lines from the P4 and its parts to the far ends of the board, drawn before the',
         'autorouter runs because it left 9 to 14 of them open (2026-11-30), and the PHY\'s 25 MHz crystal. Slow signals and',
         'DC lines: no impedance, no length rule; 0.1 mm tracks, 0.2 mm for supplies, 0.4/0.2 mm vias.',
         '',
         'The routes were found by a grid router (out/critdev/long/lmaze.py, after the p4 group\'s maze2.py: negotiated',
         'congestion) on the placed board of all other groups, and are stored here as a fixed table: nothing is computed when',
         'the placer runs. Rules kept by the router: 0.09 mm to foreign signal copper, 0.1 mm to GND / 3V3 and to the',
         'impedance classes, 0.5 mm to the board edge, 3 mm round the screw holes, no track or via in critical.NO_B / NO_F,',
         'no via under the P4 or in the In2.Cu areas of other nets, vias 0.3 mm (edge) from the fast tracks, F.Cu and B.Cu',
         'only. Closer than 0.3 mm beside a fast track (DSI, USB, SDIO, Ethernet pairs, RMII clock) and crossings of one on',
         'the other layer at 45 degrees cost more; parallel to one on the other layer is not allowed.',
         '',
         'PLACE holds the crystal\'s parts and every part a route ends on or passes near, at its place on the placed board,',
         'so that the placer leaves it there."""',
         'import math',
         '',
         'import route',
         '']
lines += XB.splitlines()
lines += ['', 'PLACE = dict(XTAL_PLACE)', 'PLACE.update({']
for r in sorted(place):
    if r in XTAL:
        continue
    x, y, rot = place[r]
    lines.append(f'    "{r}": ({x:g}, {y:g}, {rot:g}),')
lines += ['})', 'ZONES = []', 'SV = (0.4, 0.2)     # via of these lines', '',
          '# pads the routes end in, with the centre they were drawn to', 'ENDS = {']
for (r, n), (x, y) in sorted(ends.items()):
    lines.append(f'    ("{r}", "{n}"): ({x:g}, {y:g}),')
lines += ['}', '', '',
          'def build(pad):',
          '    off = [k for k, xy in ENDS.items() if math.dist(pad(*k), xy) > 1e-3]',
          '    assert not off, f"long: pads moved under the routes: {off[:6]}"',
          '    p = route.Plan()',
          '    xtal(pad, p)',
          '    for name, r in ROUTED.items():',
          '        for net, layer, width, pts in r["tracks"]:',
          '            p.track(net, layer, width, pts)',
          '        for net, x, y in r["vias"]:',
          '            p.via(net, x, y, *SV)',
          '    return p',
          '',
          '',
          '# job name (net#k: k-th missing connection of the net) -> tracks (net, layer, width, points) and vias (net, x, y)',
          'ROUTED = {']
for name in R:
    v = R[name]
    tr = ", ".join("(%r, %r, %g, %s)" % (n, l, w, "[" + ", ".join("(%g, %g)" % tuple(q) for q in pts) + "]") for n, l, w, pts in v["tracks"])
    vi = ", ".join("(%r, %g, %g)" % (n, x, y) for n, x, y in v["vias"])
    lines.append(f'    "{name}": {{"tracks": [{tr}],\n        "vias": [{vi}]}},')
lines.append("}")
LONG.write_text("\n".join(lines) + "\n")
print("wrote", LONG, len(R), "routes")
