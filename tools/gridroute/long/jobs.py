"""python3 jobs.py BOARD OUT.json [min_mm]: one job per missing connection of every slow net whose longest missing
connection is min_mm (default 5) or more: the islands of the net joined as a minimum spanning tree, longest first."""
import json, math, sys
import pcbnew
from islands import Net

MM = pcbnew.ToMM
SKIP = {"GND", "3V3", "/ethernet/PHY_XI", "/ethernet/PHY_XO", "/ethernet/PHY_X1", "/ethernet/PHY_X2"}
POWER = {"5V_SYS", "VBUS", "VIN", "VDD_MIPI", "VDD_HP", "V_ACC", "/ethernet/PHY_3V3", "/ethernet/PHY_REGOUT",
         "/misc/CAM_3V3", "/display/LED_A", "/display/LED_K", "/display/BL_SW", "/misc/BUZZER_P", "/misc/BUZZER_N"}
CSI = {f"/CSI_{a}_{b}" for a in ("CLK", "D0", "D1") for b in "PN"}
ZONE = {"VDD_HP": [(40.55, 17.05, 49.45, 25.95), (47.9, 16.1, 50.8, 17.1)]}   # In2.Cu areas that join the net's vias


def points(isl, board_pads):
    pts = []
    for t in isl:
        if t[0] == "pad":
            pts.append(board_pads[(t[1], t[2])])
        elif t[0] == "seg":
            x0, y0, x1, y1 = t[2:6]
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 0.5))
            pts += [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n + 1)]
        else:
            pts.append((t[1], t[2]))
    return pts


def main():
    board = pcbnew.LoadBoard(sys.argv[1])
    mn = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
    bp = {(fp.GetReference(), p.GetNumber()): (MM(p.GetPosition().x), MM(p.GetPosition().y)) for fp in board.GetFootprints() for p in fp.Pads()}
    names = sorted({p.GetNetname() for fp in board.GetFootprints() for p in fp.Pads()})
    jobs = []
    for name in names:
        if not name or name in SKIP or name.startswith("unconnected"):
            continue
        net = Net(board, name)
        isl = {r: net.island(r) for r in net.roots()}
        # islands joined by an In2.Cu area of the net
        zr = [r for r, it in isl.items() if any(t[0] == "via" and any(b[0] <= t[1] <= b[2] and b[1] <= t[2] <= b[3] for b in ZONE.get(name, [])) for t in it)]
        if len(zr) > 1:
            for r in zr[1:]:
                isl[zr[0]] += isl.pop(r)
        if len(isl) < 2:
            continue
        keys = list(isl)
        pts = {r: points(isl[r], bp) for r in keys}

        def dist(a, b):
            return min((math.dist(p, q), p, q) for p in pts[a] for q in pts[b])
        # Prim
        inn, edges = {keys[0]}, []
        while len(inn) < len(keys):
            d, a, b, p, q = min((dist(a, b)[0], a, b) + dist(a, b)[1:] for a in inn for b in keys if b not in inn)
            edges.append((d, a, b, p, q))
            inn.add(b)
        if max(e[0] for e in edges) < mn:
            continue
        w = 0.2 if name in POWER else 0.1041 if name in CSI else 0.1
        for k, (d, a, b, p, q) in enumerate(edges):
            m = 4.0 + 0.25 * d
            box = [min(p[0], q[0]) - m, min(p[1], q[1]) - m, max(p[0], q[0]) + m, max(p[1], q[1]) + m]
            jobs.append(dict(name=f"{name}#{k}", net=name, w=w, box=box, a={"island": isl[a]}, b={"island": isl[b]},
                             d=round(d, 2), via=1.0))
    jobs.sort(key=lambda j: -j["d"])
    json.dump(jobs, open(sys.argv[2], "w"))
    for j in jobs:
        print(f"{j['name']:34s} {j['d']:6.2f} w {j['w']}")
    print(len(jobs), "jobs")


if __name__ == "__main__":
    main()
