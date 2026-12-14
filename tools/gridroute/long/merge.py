"""python3 merge.py BOARD ROUTES.json: adds the routes of ROUTES.json to tools/crit/long.py (ROUTED), with the pads they
end in (ENDS) and the parts they end on or pass within 0.3 mm of, or whose courtyard meets the placer's keep-out round
the new tracks (PLACE), at their place on BOARD; parts fixed already (pcb.FIXED, critical.PLACE) are left out.
embed.py's rules, but the routes already in long.py stay."""
import json, math, pathlib, re, sys
sys.path.insert(0, "../../../tools")
import pcbnew
import pcb, route, critical

MM = pcbnew.ToMM
LONG = pathlib.Path("../../../tools/crit/long.py")
b = pcbnew.LoadBoard(sys.argv[1])
R = {k: v for k, v in json.load(open(sys.argv[2])).items() if "fail" not in v}
plan = route.Plan()
for v in R.values():
    for net, lay, w, pts in v["tracks"]:
        plan.track(net, lay, w, [tuple(p) for p in pts])
    for net, x, y in v["vias"]:
        plan.via(net, x, y, 0.4, 0.2)
segs, keep = list(plan.segments()), plan.keepouts()
fixed = set(critical.PLACE) | set(pcb.FIXED)


def pad_dist(p, a, c):
    bb = p.GetBoundingBox()
    x0, y0, x1, y1 = MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom())
    n = max(2, int(math.dist(a, c) / 0.05))
    return min(math.hypot(max(x0 - q[0], q[0] - x1, 0), max(y0 - q[1], q[1] - y1, 0))
               for q in ((a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n) for k in range(n + 1)))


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
            if not p.IsOnLayer(b.GetLayerID(lay)):
                continue
            d = pad_dist(p, a, c) - w / 2
            if p.GetNetname() == net and d <= 0:
                ends[(ref, p.GetNumber())] = (round(MM(p.GetPosition().x), 4), round(MM(p.GetPosition().y), 4))
                why[ref] = "end"
            elif d < 0.3:
                why.setdefault(ref, "near")
        for net, x, y, dia, drill in plan.vias:
            bb = p.GetBoundingBox()
            d = math.hypot(max(MM(bb.GetLeft()) - x, x - MM(bb.GetRight()), 0), max(MM(bb.GetTop()) - y, y - MM(bb.GetBottom()), 0)) - dia / 2
            if d < 0.3:
                why.setdefault(ref, "near")
    if ref in why and ref not in fixed:
        place[ref] = pos
for r in sorted(why):
    print(f"  {r:6s} {why[r]:8s} {'PLACE ' + str(place[r]) if r in place else 'fixed already'}")
text = LONG.read_text()
old_names = set(re.findall(r'^    "([^"]+)": \{"tracks"', text, re.M))
clash = old_names & set(R)
assert not clash, f"route names already in long.py: {clash}"
i = text.index("\n})\nZONES")
text = text[:i] + "".join(f'\n    "{r}": ({x:g}, {y:g}, {rot:g}),' for r, (x, y, rot) in sorted(place.items())) + text[i:]
i = text.index("\n}\n", text.index("ENDS = {"))
have = set(re.findall(r'^    \("([^"]+)", "([^"]+)"\)', text, re.M))
text = text[:i] + "".join(f'\n    ("{r}", "{n}"): ({x:g}, {y:g}),' for (r, n), (x, y) in sorted(ends.items()) if (r, n) not in have) + text[i:]
lines = []
for name, v in R.items():
    tr = ", ".join("(%r, %r, %g, %s)" % (n, l, w, "[" + ", ".join("(%g, %g)" % tuple(q) for q in pts) + "]") for n, l, w, pts in v["tracks"])
    vi = ", ".join("(%r, %g, %g)" % (n, x, y) for n, x, y in v["vias"])
    lines.append(f'    "{name}": {{"tracks": [{tr}],\n        "vias": [{vi}]}},')
i = text.rindex("\n}")
text = text[:i] + "\n" + "\n".join(lines) + text[i:]
LONG.write_text(text)
print("added", len(R), "routes,", len(place), "PLACE,", len(ends), "ENDS")
