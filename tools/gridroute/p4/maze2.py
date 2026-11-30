"""Negotiated-congestion version of maze.py (PathFinder): every pass routes all jobs; overlaps between the jobs'
own routes are allowed but cost more each pass (present and history cost) until none is left.

  python3 maze2.py BOARD JOBS.json OUT.json [passes]
"""
import heapq, json, math, sys
import numpy as np
import pcbnew
import maze
from maze import G, CLR, CLR_I, IMP, MARGIN, VR, NO_B, NO_F, CHIP, simplify

BOX = (0.0, 0.0, 74.0, 72.0)
OW = 0.075          # half width assumed for the other routes of this session


class Glob:
    def __init__(self):
        self.nx, self.ny = int(BOX[2] / G) + 1, int(BOX[3] / G) + 1
        self.X = np.arange(self.nx) * G
        self.Y = np.arange(self.ny) * G

    def region(self, kind, g, infl):
        """(j0, j1, i0, i1, mask) of the cells within infl of the shape."""
        if kind == "circ":
            bx = (g[0] - g[2] - infl, g[1] - g[2] - infl, g[0] + g[2] + infl, g[1] + g[2] + infl)
        else:
            x0, y0, x1, y1, h = g
            bx = (min(x0, x1) - h - infl, min(y0, y1) - h - infl, max(x0, x1) + h + infl, max(y0, y1) + h + infl)
        i0, i1 = max(0, int(bx[0] / G)), min(self.nx, int(bx[2] / G) + 2)
        j0, j1 = max(0, int(bx[1] / G)), min(self.ny, int(bx[3] / G) + 2)
        XX, YY = np.meshgrid(self.X[i0:i1], self.Y[j0:j1])
        if kind == "circ":
            m = np.hypot(XX - g[0], YY - g[1]) < g[2] + infl
        else:
            x0, y0, x1, y1, h = g
            vx, vy = x1 - x0, y1 - y0
            l2 = vx * vx + vy * vy
            t = np.clip(((XX - x0) * vx + (YY - y0) * vy) / l2, 0, 1) if l2 > 1e-12 else 0
            m = np.hypot(XX - x0 - t * vx, YY - y0 - t * vy) < h + infl
        return j0, j1, i0, i1, m


GL = Glob()


def snap(box):
    return (math.floor(box[0] / G) * G, math.floor(box[1] / G) * G, math.ceil(box[2] / G) * G, math.ceil(box[3] / G) * G)


class Job:
    def __init__(self, its, job, pads):
        self.job, self.net, self.w = job, job["net"], job["w"]
        box = snap(job["box"])
        self.gr = gr = maze.Grid(box)
        self.oj, self.oi = int(round(box[1] / G)), int(round(box[0] / G))
        w, net = self.w, self.net
        self.tr = {"F": np.zeros((gr.ny, gr.nx), bool), "B": np.zeros((gr.ny, gr.nx), bool)}
        self.vb = np.zeros((gr.ny, gr.nx), bool)
        self.own = {"F": np.zeros((gr.ny, gr.nx), bool), "B": np.zeros((gr.ny, gr.nx), bool)}
        for n, lays, kind, g in its:
            if n == net and n != "":
                if kind != "rect":
                    for L in lays:
                        gr.stamp(self.own[L], kind, g, 0.0)
                continue
            c = CLR_I if n.startswith(IMP) else CLR
            for L in lays:
                gr.stamp(self.tr[L], kind, g, c + w / 2 + MARGIN)
            gr.stamp(self.vb, kind, g, c + VR + MARGIN)
        for n, lays, kind, g in its:
            if kind == "rect" and n == net:
                gr.stamp(self.vb, "rect", g, VR * 0.75)      # no via in a pad of its own net either
        for b in NO_B:
            gr.stamp(self.tr["B"], "rect", b, w / 2)
            gr.stamp(self.vb, "rect", b, VR)
        for b in NO_F:
            gr.stamp(self.tr["F"], "rect", b, w / 2)
        gr.stamp(self.vb, "rect", CHIP, 0.0)
        for b in job.get("keep", []):
            for l in (b[4] if len(b) > 4 else "FB"):
                gr.stamp(self.tr[l], "rect", b[:4], w / 2)
            gr.stamp(self.vb, "rect", b[:4], VR)
        for b in job.get("novia", []):
            gr.stamp(self.vb, "rect", b, VR)
        self.layers = job.get("layers", ["F", "B"])
        self.A = self.term(job["a"], pads)
        self.B = self.term(job["b"], pads)
        for c in (self.A | self.B) - {"NET"}:
            self.tr[c[2]][c[0], c[1]] = False
        self.route = None

    def term(self, t, pads):
        gr, w = self.gr, self.w
        cells = set()
        if "pad" in t:
            p = pads[(t["pad"][0], str(t["pad"][1]))]
            s = min(w / 2, 0.12)
            sh = -s if min(p[0][2] - p[0][0], p[0][3] - p[0][1]) > 2 * s + 0.06 else 0.0
            for L in p[1]:
                m = np.zeros((gr.ny, gr.nx), bool)
                if p[2]:        # round pad: the inscribed circle, less the track's half width
                    r = (p[0][2] - p[0][0]) / 2
                    gr.stamp(m, "circ", ((p[0][0] + p[0][2]) / 2, (p[0][1] + p[0][3]) / 2, r), -w / 2 - 0.05)
                else:
                    gr.stamp(m, "rect", p[0], sh)
                cells |= {(j, i, L) for j, i in zip(*np.nonzero(m))}
        elif "pt" in t:
            j, i = gr.cell(*t["pt"][:2])
            cells.add((j, i, t["pt"][2]))
        else:
            cells = {"NET"}
        return cells


def run(board_path, jobs_path, out_path, passes):
    board = pcbnew.LoadBoard(board_path)
    MM = pcbnew.ToMM
    pads = {}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            lays = ("F" if p.IsOnLayer(pcbnew.F_Cu) else "") + ("B" if p.IsOnLayer(pcbnew.B_Cu) else "")
            pads[(fp.GetReference(), p.GetNumber())] = ((MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom())), lays,
                                                        p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE)
    its = maze.items(board)
    jobs = [Job(its, j, pads) for j in json.load(open(jobs_path))]
    occ = {"F": np.zeros((GL.ny, GL.nx), np.int16), "B": np.zeros((GL.ny, GL.nx), np.int16)}
    vocc = np.zeros((GL.ny, GL.nx), np.int16)
    hist = {"F": np.zeros((GL.ny, GL.nx), np.float32), "B": np.zeros((GL.ny, GL.nx), np.float32)}
    zones = {}          # job index -> list of (array name, j0, j1, i0, i1, mask)
    copper = {}         # job index -> list of (layer, j0, j1, i0, i1, mask) of its copper
    pres = 0.5
    best = None
    for it in range(passes):
        for k, jb in enumerate(jobs):
            for (a, j0, j1, i0, i1, m) in zones.pop(k, []):
                (vocc if a == "V" else occ[a])[j0:j1, i0:i1] -= m
            copper.pop(k, None)
            same = [q for q, o in enumerate(jobs) if o.net == jb.net and q != k]
            r = astar(jb, occ, vocc, hist, pres, [zones.get(q, []) for q in same], [copper.get(q, []) for q in same if q < k])
            jb.route = r
            if "fail" in r:
                continue
            zs, cs = [], []
            for net, lay, w, pts in r["tracks"]:
                L = lay[0]
                for a, b in zip(pts, pts[1:]):
                    g = (a[0], a[1], b[0], b[1], w / 2)
                    zs.append((L,) + GL.region("seg", g, OW + CLR_I + MARGIN))
                    zs.append(("V",) + GL.region("seg", g, VR + CLR_I + MARGIN))
                    cs.append((L,) + GL.region("seg", g, 0.0))
            for net, x, y in r["vias"]:
                g = (x, y, VR)
                for L in "FB":
                    zs.append((L,) + GL.region("circ", g, OW + CLR_I + MARGIN))
                    cs.append((L,) + GL.region("circ", g, 0.0))
                zs.append(("V",) + GL.region("circ", g, VR + CLR_I + MARGIN))
            for (a, j0, j1, i0, i1, m) in zs:
                (vocc if a == "V" else occ[a])[j0:j1, i0:i1] += m
            zones[k], copper[k] = zs, cs
        # conflicts: centre cells of a job's route inside another net's zone
        bad, fails = 0, [jb.job["name"] for jb in jobs if "fail" in jb.route]
        for k, jb in enumerate(jobs):
            if "fail" in jb.route:
                continue
            mine = {}
            for q, o in enumerate(jobs):
                if o.net == jb.net:
                    for (a, j0, j1, i0, i1, m) in zones.get(q, []):
                        mine.setdefault(a, []).append((j0, j1, i0, i1, m))
            for (j, i, L) in jb.cells:
                o = occ[L][j, i] - sum(int(m[j - j0, i - i0]) for (j0, j1, i0, i1, m) in mine.get(L, []) if j0 <= j < j1 and i0 <= i < i1)
                if o > 0:
                    bad += 1
                    hist[L][j, i] += 1.0
            for (j, i) in jb.vcells:
                o = vocc[j, i] - sum(int(m[j - j0, i - i0]) for (j0, j1, i0, i1, m) in mine.get("V", []) if j0 <= j < j1 and i0 <= i < i1)
                if o > 0:
                    bad += 1
                    for L in "FB":
                        hist[L][j, i] += 1.0
        print(f"pass {it}: {bad} conflicting cells, {len(fails)} failed {fails}", file=sys.stderr, flush=True)
        if best is None or (len(fails), bad) < best[0]:
            best = ((len(fails), bad), {jb.job["name"]: jb.route for jb in jobs})
            json.dump(best[1], open(out_path, "w"))
        if bad == 0 and not fails:
            break
        pres *= 1.8


def astar(jb, occ, vocc, hist, pres, same_zones, same_copper):
    gr = jb.gr
    sl = (slice(jb.oj, jb.oj + gr.ny), slice(jb.oi, jb.oi + gr.nx))
    oc = {L: occ[L][sl].astype(np.float32) for L in "FB"}
    vo = vocc[sl].astype(np.float32)
    for zs in same_zones:
        for (a, j0, j1, i0, i1, m) in zs:
            arr = vo if a == "V" else oc[a]
            jj0, ii0 = j0 - jb.oj, i0 - jb.oi
            a0, b0 = max(0, jj0), max(0, ii0)
            a1, b1 = min(gr.ny, jj0 + m.shape[0]), min(gr.nx, ii0 + m.shape[1])
            if a0 < a1 and b0 < b1:
                arr[a0:a1, b0:b1] -= m[a0 - jj0:a1 - jj0, b0 - ii0:b1 - ii0]
    cost = {L: (1 + hist[L][sl]) * (1 + pres * np.maximum(oc[L], 0)) for L in "FB"}
    vcost = (1 + hist["F"][sl] + hist["B"][sl]) * (1 + pres * np.maximum(vo, 0)) * jb.job.get("via", 1.0) / G

    def netcells():
        cells = set()
        for L in "FB":
            for j, i in zip(*np.nonzero(jb.own[L])):
                cells.add((j, i, L))
        for cs in same_copper:
            for (L, j0, j1, i0, i1, m) in cs:
                for dj, di in zip(*np.nonzero(m)):
                    j, i = j0 + dj - jb.oj, i0 + di - jb.oi
                    if 0 <= j < gr.ny and 0 <= i < gr.nx:
                        cells.add((j, i, L))
        return cells
    A = netcells() if jb.A == {"NET"} else jb.A
    B = netcells() if jb.B == {"NET"} else jb.B
    A = {c for c in A if c[2] in jb.layers}
    B = {c for c in B if c[2] in jb.layers}
    if not A or not B:
        jb.cells, jb.vcells = [], []
        return {"fail": "empty terminal"}
    tr, vb, layers = jb.tr, jb.vb, jb.layers
    tp = jb.job.get("turn", 0.3)
    dirs = [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)]
    bj = np.array([c[0] for c in B]); bi = np.array([c[1] for c in B])
    cj, ci = bj.mean(), bi.mean()
    h = lambda j, i: math.hypot(j - cj, i - ci)
    best, prev, pq = {}, {}, []
    for (j, i, L) in A:
        if not tr[L][j, i] or (j, i, L) in jb.A:
            s = (j, i, L, -1)
            best[s] = 0.0
            heapq.heappush(pq, (h(j, i), 0.0, s, None))
    goal, n = None, 0
    while pq:
        f, g, s, par = heapq.heappop(pq)
        if s in prev:
            continue
        prev[s] = par
        j, i, L, d = s
        if (j, i, L) in B:
            goal = s
            break
        n += 1
        if n > 6_000_000:
            break
        cL = cost[L]
        for k, (dj, di) in enumerate(dirs):
            jj, ii = j + dj, i + di
            if not (0 <= jj < gr.ny and 0 <= ii < gr.nx) or tr[L][jj, ii]:
                continue
            if dj and di and (tr[L][j, ii] or tr[L][jj, i]):
                continue
            c = g + (1.4142 if dj and di else 1.0) * cL[jj, ii] + (0 if d in (-1, k) else tp * (1 + min(abs(k - d), 8 - abs(k - d))))
            t = (jj, ii, L, k)
            if c < best.get(t, 1e18):
                best[t] = c
                heapq.heappush(pq, (c + h(jj, ii), c, t, s))
        if len(layers) == 2 and not vb[j, i] and d != -2:
            L2 = "B" if L == "F" else "F"
            if not tr[L2][j, i]:
                t = (j, i, L2, -2)
                c = g + vcost[j, i]
                if c < best.get(t, 1e18):
                    best[t] = c
                    heapq.heappush(pq, (c + h(j, i), c, t, s))
    if goal is None:
        jb.cells, jb.vcells = [], []
        return {"fail": f"no path ({n} states)"}
    path = []
    s = goal
    while s is not None:
        path.append(s)
        s = prev[s]
    path.reverse()
    jb.cells = [(j + jb.oj, i + jb.oi, L) for (j, i, L, d) in path]
    jb.vcells = []
    tracks, vias, cur = [], [], []
    curL = path[0][2]
    for (j, i, L, d) in path:
        p = gr.xy(j, i)
        if L != curL:
            if len(cur) > 1:
                tracks.append([jb.net, curL + ".Cu", jb.w, simplify(cur)])
            vias.append([jb.net, p[0], p[1]])
            jb.vcells.append((j + jb.oj, i + jb.oi))
            cur, curL = [p], L
        else:
            cur.append(p)
    if len(cur) > 1:
        tracks.append([jb.net, curL + ".Cu", jb.w, simplify(cur)])
    return {"tracks": tracks, "vias": vias}


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 20)
