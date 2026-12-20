"""python3 quality.py BOARD ROUTES.json CRIT.json: per route length, vias, width; and the brief's rules against the fast
tracks on BOARD (the board without the routes): run beside a fast track closer than 0.3 mm (edge to edge, same layer),
crossings of a fast track on the other layer and their angle, vias near fast tracks, vias in NO_B / under the P4 /
in In2.Cu areas of other nets, tracks in NO_B (B.Cu) / NO_F (F.Cu)."""
import json, math, sys, collections
import pcbnew
from lmaze import FAST
from islands import seg_dist, seg_seg

MM = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
R = json.load(open(sys.argv[2]))
crit = json.load(open(sys.argv[3]))
CHIP = crit["CHIP"]
fast = []
for t in b.GetTracks():
    if t.GetNetname() in FAST and t.GetClass() != "PCB_VIA":
        L = {pcbnew.F_Cu: "F.Cu", pcbnew.B_Cu: "B.Cu", pcbnew.In2_Cu: "In2.Cu"}.get(t.GetLayer())
        if L:
            fast.append((t.GetNetname(), L, (MM(t.GetStart().x), MM(t.GetStart().y)), (MM(t.GetEnd().x), MM(t.GetEnd().y)), MM(t.GetWidth()) / 2))
inbox = lambda x, y, bx, m=0: bx[0] - m < x < bx[2] + m and bx[1] - m < y < bx[3] + m
rows, near_tot, cross_bad, issues = [], collections.Counter(), [], []
for name, r in R.items():
    if "fail" in r:
        rows.append((name, "FAIL", 0, 0, 0, ""))
        continue
    Lsum, lays = 0.0, set()
    for net, lay, w, pts in r["tracks"]:
        lays.add(lay[0])
        for a, c in zip(pts, pts[1:]):
            a, c = tuple(a), tuple(c)
            Lsum += math.dist(a, c)
            n = max(1, int(math.dist(a, c) / 0.025))
            for k in range(n):         # beside a fast track on the same layer
                p = (a[0] + (c[0] - a[0]) * (k + 0.5) / n, a[1] + (c[1] - a[1]) * (k + 0.5) / n)
                if any(fl == lay and seg_dist(p, fa, fc) - fh - w / 2 < 0.3 for fn, fl, fa, fc, fh in fast):
                    near_tot[name] += math.dist(a, c) / n
            for fn, fl, fa, fc, fh in fast:     # crossing on the other outer layer (In2.Cu lies between two planes)
                if fl != lay and fl != "In2.Cu" and seg_seg(a, c, fa, fc) < fh + w / 2 - 1e-6 and math.dist(a, c) > 1e-6 and math.dist(fa, fc) > 1e-6:
                    u = ((c[0] - a[0]) / math.dist(a, c), (c[1] - a[1]) / math.dist(a, c))
                    v = ((fc[0] - fa[0]) / math.dist(fa, fc), (fc[1] - fa[1]) / math.dist(fa, fc))
                    ang = math.degrees(math.acos(min(1, abs(u[0] * v[0] + u[1] * v[1]))))
                    if ang < 89:
                        cross_bad.append((name, fn, round(ang), (round(a[0], 2), round(a[1], 2))))
            if lay == "B.Cu" and any(seg_seg(a, c, (bx[0], bx[1]), (bx[2], bx[1])) < 0 for bx in crit["NO_B"]):
                pass
            for bx in (crit["NO_B"] if lay == "B.Cu" else crit["NO_F"]):
                if any(inbox(a[0] + (c[0] - a[0]) * k / 20, a[1] + (c[1] - a[1]) * k / 20, bx, w / 2) for k in range(21)):
                    issues.append((name, f"track in NO_{lay[0]} {bx}"))
    for net, x, y in r["vias"]:
        if inbox(x, y, CHIP):
            issues.append((name, f"via under the P4 at ({x},{y})"))
        for bx in crit["NO_B"]:
            if inbox(x, y, bx, 0.2):
                issues.append((name, f"via in NO_B at ({x},{y})"))
        for lay, zn, bx in crit["ZONES"]:
            if zn != net and inbox(x, y, bx, 0.2):
                issues.append((name, f"via in the plane area {zn} {bx} at ({x},{y})"))
        for bx in crit.get("NO_VIA", []):
            if inbox(x, y, bx, 0.2):
                issues.append((name, f"via in NO_VIA {bx} at ({x},{y})"))
        d = min((seg_dist((x, y), fa, fc) - fh - 0.2 for fn, fl, fa, fc, fh in fast), default=9)
        if d < 0.3:
            issues.append((name, f"via {d:.3f} mm (edge) from a fast track at ({x},{y})"))
    rows.append((name, round(Lsum, 2), len(r["vias"]), r["tracks"][0][2] if r["tracks"] else 0, "".join(sorted(lays)), round(near_tot[name], 2)))
print(f"{'route':34s} {'mm':>7s} {'mil':>7s} vias width layers  beside-fast<0.3mm")
for name, L, v, w, lays, nr in sorted(rows, key=lambda r: r[0]):
    if L == "FAIL":
        print(f"{name:34s} FAIL")
        continue
    print(f"{name:34s} {L:7.2f} {L / 0.0254:7.0f} {v:4d} {w:5g} {lays:6s} {nr:5.2f}" + ("  > 2 mm" if nr > 2 else ""))
print("total mm", round(sum(r[1] for r in rows if r[1] != "FAIL"), 1), "vias", sum(r[2] for r in rows if r[1] != "FAIL"))
print("crossings of fast tracks not at a right angle:", len(cross_bad))
for c in cross_bad:
    print("  ", c)
print("other issues:", len(issues))
for i in issues:
    print("  ", i)
