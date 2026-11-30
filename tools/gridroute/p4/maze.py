"""Grid router (scratch tool for the p4 group): routes jobs on a harness board around the copper that is there.

  python3 maze.py BOARD JOBS.json OUT.json

JOBS.json: [{"name", "net", "w", "box": [x0,y0,x1,y1], "a": TERM, "b": TERM, "via": cost_mm, "layers": ["F","B"]}]
TERM: {"pad": [ref, num]} | {"pt": [x, y, "F"|"B"]} | {"net": true}  (any copper of the net already there)
Jobs run in order; each result is added as an obstacle for the next. OUT.json: {name: {"tracks": [[net, layer,
width, pts]], "vias": [[net, x, y]]}} or {"name": {"fail": "..."}}.
"""
import heapq, json, math, sys
import numpy as np
import pcbnew

G = 0.05            # grid
CLR = 0.09          # clearance to foreign copper of the default class
CLR_I = 0.1         # ... of the impedance classes
IMP = ("/DSI", "/CSI", "/RMII", "/ETH_", "/ethernet/PHY_", "/SDIO", "/wifi/SDIO", "/USBC_D", "/USBC_CONN", "/ACC_USB")
MARGIN = 0.005      # rasterisation slack (the harness DRC is the check)
VR = 0.2            # via radius (0.4 / 0.2 via)
MM = pcbnew.ToMM
NO_B = [(38.5, 7.7, 44.1, 12.1), (39.9, 12.2, 41.05, 15.45), (41.65, 12.2, 43.3, 15.45), (41.05, 12.65, 41.65, 15.45)]
NO_F = NO_B
CHIP = (39.355, 15.855, 50.645, 27.145)     # U1 courtyard: no new via under the chip


def items(board):
    """[(net, layer 'F'|'B'|'FB', kind, geometry)] kind seg: (x0,y0,x1,y1,half) ; rect: (x0,y0,x1,y1) ; circ: (x,y,r)"""
    out = []
    for t in board.GetTracks():
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            out.append((n, "FB", "circ", (MM(t.GetPosition().x), MM(t.GetPosition().y), MM(t.GetWidth(pcbnew.F_Cu)) / 2)))
        else:
            lay = {pcbnew.F_Cu: "F", pcbnew.B_Cu: "B"}.get(t.GetLayer())
            if lay:
                s, e = t.GetStart(), t.GetEnd()
                out.append((n, lay, "seg", (MM(s.x), MM(s.y), MM(e.x), MM(e.y), MM(t.GetWidth()) / 2)))
    for fp in board.GetFootprints():
        for p in fp.Pads():
            lays = ("F" if p.IsOnLayer(pcbnew.F_Cu) else "") + ("B" if p.IsOnLayer(pcbnew.B_Cu) else "")
            if not lays:
                continue
            bb = p.GetBoundingBox()
            out.append((p.GetNetname(), lays, "rect", (MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom()))))
            if p.GetDrillSize().x > 0:
                pass
    for z in board.Zones():
        lay = {pcbnew.F_Cu: "F", pcbnew.B_Cu: "B"}.get(z.GetLayer())
        if lay and z.IsFilled():
            bb = z.GetBoundingBox()
            out.append((z.GetNetname(), lay, "rect", (MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom()))))
    return out


class Grid:
    def __init__(self, box):
        self.x0, self.y0 = box[0], box[1]
        self.nx, self.ny = int((box[2] - box[0]) / G) + 1, int((box[3] - box[1]) / G) + 1
        self.X = self.x0 + np.arange(self.nx) * G
        self.Y = self.y0 + np.arange(self.ny) * G

    def stamp(self, arr, kind, g, infl):
        if kind == "circ":
            x, y, r = g
            bx = (x - r - infl, y - r - infl, x + r + infl, y + r + infl)
        elif kind == "rect":
            bx = (g[0] - infl, g[1] - infl, g[2] + infl, g[3] + infl)
        else:
            x0, y0, x1, y1, h = g
            bx = (min(x0, x1) - h - infl, min(y0, y1) - h - infl, max(x0, x1) + h + infl, max(y0, y1) + h + infl)
        i0, i1 = max(0, int((bx[0] - self.x0) / G)), min(self.nx, int((bx[2] - self.x0) / G) + 2)
        j0, j1 = max(0, int((bx[1] - self.y0) / G)), min(self.ny, int((bx[3] - self.y0) / G) + 2)
        if i0 >= i1 or j0 >= j1:
            return
        XX, YY = np.meshgrid(self.X[i0:i1], self.Y[j0:j1])
        if kind == "circ":
            m = np.hypot(XX - g[0], YY - g[1]) < g[2] + infl
        elif kind == "rect" and infl <= 0:
            m = (XX >= g[0] - infl) & (XX <= g[2] + infl) & (YY >= g[1] - infl) & (YY <= g[3] + infl)
        elif kind == "rect":
            dx = np.maximum(np.maximum(g[0] - XX, XX - g[2]), 0)
            dy = np.maximum(np.maximum(g[1] - YY, YY - g[3]), 0)
            m = np.hypot(dx, dy) < infl
        else:
            x0, y0, x1, y1, h = g
            vx, vy = x1 - x0, y1 - y0
            l2 = vx * vx + vy * vy
            t = np.clip(((XX - x0) * vx + (YY - y0) * vy) / l2, 0, 1) if l2 > 1e-12 else 0
            m = np.hypot(XX - x0 - t * vx, YY - y0 - t * vy) < h + infl
        arr[j0:j1, i0:i1] |= m

    def cell(self, x, y):
        return int(round((y - self.y0) / G)), int(round((x - self.x0) / G))

    def xy(self, j, i):
        return (round(self.x0 + i * G, 4), round(self.y0 + j * G, 4))


def route(its, job):
    gr = Grid(job["box"])
    w, net = job["w"], job["net"]
    tr = {"F": np.zeros((gr.ny, gr.nx), bool), "B": np.zeros((gr.ny, gr.nx), bool)}
    vb = np.zeros((gr.ny, gr.nx), bool)
    own = {"F": np.zeros((gr.ny, gr.nx), bool), "B": np.zeros((gr.ny, gr.nx), bool)}
    for n, lays, kind, g in its:
        if n == net and n != "":
            if kind != "rect":          # the net's tracks and vias (pads only through the tracks that reach them)
                for L in lays:
                    gr.stamp(own[L], kind, g, 0.0)
            continue
        c = CLR_I if n.startswith(IMP) else CLR
        for L in lays:
            gr.stamp(tr[L], kind, g, c + w / 2 + MARGIN)
        gr.stamp(vb, kind, g, c + VR + MARGIN)
    for b in NO_B:
        gr.stamp(tr["B"], "rect", b, w / 2)
        gr.stamp(vb, "rect", b, VR)
    for b in NO_F:
        gr.stamp(tr["F"], "rect", b, w / 2)
    gr.stamp(vb, "rect", CHIP, 0.0)
    for b in job.get("keep", []):
        L = b[4] if len(b) > 4 else "FB"
        for l in L:
            gr.stamp(tr[l], "rect", b[:4], w / 2)
        gr.stamp(vb, "rect", b[:4], VR)
    for b in job.get("novia", []):
        gr.stamp(vb, "rect", b, VR)
    layers = job.get("layers", ["F", "B"])

    def term(t):
        cells = set()
        if "pad" in t:
            for n, lays, kind, g in its:
                pass
            ref, num = t["pad"]
            p = PADS[(ref, str(num))]
            m = {L: np.zeros((gr.ny, gr.nx), bool) for L in "FB"}
            for L in p[1]:
                gr.stamp(m[L], "rect", p[0], -min(w / 2, 0.12) if min(p[0][2] - p[0][0], p[0][3] - p[0][1]) > 2 * min(w / 2, 0.12) + 0.06 else 0.0)
                for j, i in zip(*np.nonzero(m[L])):
                    cells.add((j, i, L))
        elif "pt" in t:
            x, y, L = t["pt"]
            j, i = gr.cell(x, y)
            cells.add((j, i, L))
        else:
            for L in "FB":
                for j, i in zip(*np.nonzero(own[L])):
                    cells.add((j, i, L))
        return cells
    A, B = term(job["a"]), term(job["b"])
    for (j, i, L) in A | B:
        tr[L][j, i] = False           # terminal cells are free by definition
    A = {c for c in A if c[2] in layers}
    B = {c for c in B if c[2] in layers}
    if not A or not B:
        return {"fail": "empty terminal"}
    vc = job.get("via", 1.0) / G
    tp = job.get("turn", 0.3)
    dirs = [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)]
    bj = np.array([c[0] for c in B]); bi = np.array([c[1] for c in B])
    cj, ci = bj.mean(), bi.mean()
    h = lambda j, i: math.hypot(j - cj, i - ci) * 0.5
    best = {}
    pq = []
    for (j, i, L) in A:
        s = (j, i, L, -1)
        best[s] = 0.0
        heapq.heappush(pq, (h(j, i), 0.0, s, None))
    prev = {}
    goal = None
    n = 0
    while pq:
        f, g, s, par = heapq.heappop(pq)
        if best.get(s, 1e18) < g - 1e-9 or s in prev:
            continue
        prev[s] = par
        j, i, L, d = s
        if (j, i, L) in B:
            goal = s
            break
        n += 1
        if n > 3_000_000:
            break
        for k, (dj, di) in enumerate(dirs):
            jj, ii = j + dj, i + di
            if not (0 <= jj < gr.ny and 0 <= ii < gr.nx) or tr[L][jj, ii]:
                continue
            if dj and di and (tr[L][j, ii] or tr[L][jj, i]):
                continue
            c = g + (1.4142 if dj and di else 1.0) + (0 if d in (-1, k) else tp * (1 + min(abs(k - d), 8 - abs(k - d))))
            t = (jj, ii, L, k)
            if c < best.get(t, 1e18):
                best[t] = c
                heapq.heappush(pq, (c + h(jj, ii), c, t, s))
        if len(layers) == 2 and not vb[j, i] and d != -2:
            L2 = "B" if L == "F" else "F"
            if not tr[L2][j, i]:
                t = (j, i, L2, -2)
                c = g + vc
                if c < best.get(t, 1e18):
                    best[t] = c
                    heapq.heappush(pq, (c + h(j, i), c, t, s))
    if goal is None:
        return {"fail": f"no path ({n} states)"}
    path = []
    s = goal
    while s is not None:
        path.append(s)
        s = prev[s]
    path.reverse()
    tracks, vias, cur = [], [], []
    curL = path[0][2]
    for (j, i, L, d) in path:
        p = gr.xy(j, i)
        if L != curL:
            if len(cur) > 1:
                tracks.append([net, curL + ".Cu", w, simplify(cur)])
            vias.append([net, p[0], p[1]])
            cur, curL = [p], L
        else:
            cur.append(p)
    if len(cur) > 1:
        tracks.append([net, curL + ".Cu", w, simplify(cur)])
    return {"tracks": tracks, "vias": vias}


def simplify(pts):
    out = [pts[0]]
    for k in range(1, len(pts) - 1):
        a, b, c = out[-1], pts[k], pts[k + 1]
        if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9:
            out.append(b)
    out.append(pts[-1])
    return out


def main():
    board = pcbnew.LoadBoard(sys.argv[1])
    global PADS
    PADS = {}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            lays = ("F" if p.IsOnLayer(pcbnew.F_Cu) else "") + ("B" if p.IsOnLayer(pcbnew.B_Cu) else "")
            PADS[(fp.GetReference(), p.GetNumber())] = ((MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom())), lays)
    its = items(board)
    jobs = json.load(open(sys.argv[2]))
    res = {}
    for job in jobs:
        r = route(its, job)
        res[job["name"]] = r
        print(job["name"], "FAIL " + r["fail"] if "fail" in r else f"{len(r['tracks'])} tracks {len(r['vias'])} vias", file=sys.stderr)
        for net, lay, w, pts in r.get("tracks", []):
            for a, b in zip(pts, pts[1:]):
                its.append((net, lay[0], "seg", (a[0], a[1], b[0], b[1], w / 2)))
        for net, x, y in r.get("vias", []):
            its.append((net, "FB", "circ", (x, y, VR)))
    json.dump(res, open(sys.argv[3], "w"))


if __name__ == "__main__":
    main()
