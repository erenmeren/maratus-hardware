"""Grid router for group long (negotiated congestion, PathFinder).

  python3 lmaze.py BOARD CRIT.json JOBS.json OUT.json [passes]

CRIT.json: critical.ZONES / NO_B / NO_F / NO_TRACK / NO_VIA after critical.build(), and the P4's courtyard (critinfo.py).
JOBS.json: [{"name", "net", "w", "box": [x0,y0,x1,y1], "a": TERM, "b": TERM, "via": cost_mm, "layers": ["F","B"],
             "fcost": factor of an F.Cu step}]
TERM: {"pad": [ref, num]} | {"island": [["pad", ref, num] | ["seg", L, x0, y0, x1, y1, half] | ["via", x, y, r]]}
Rules: board edge 0.5 mm (rounded corners), NPTH holes, screw holes 3 mm, 0.3 mm edge to edge from
the fast nets' tracks on the same layer, crossings of a fast track on the other layer only at a right angle, no via
in the plane areas of other nets (critical.ZONES) or in critical.NO_VIA, no via under the P4, NO_B / NO_F / NO_TRACK.
The tracks on In2.Cu stop vias (through vias only), 0.3 mm edge to edge
if the track is a fast one; the routes themselves stay on F.Cu and B.Cu.
OUT.json: {name: {"tracks": [[net, layer, width, pts]], "vias": [[net, x, y]]}} or {name: {"fail": "..."}}.
"""
import ctypes, json, math, os, sys
import numpy as np
import pcbnew

G = 0.05
CLR = 0.1           # to foreign copper (board rule 0.09; 0.1 keeps the plane fan-out's own test true)
CLR_I = 0.1
MARGIN = 0.012      # rasterisation slack
VR = 0.2            # via radius (0.4 / 0.2)
FASTSP = 0.3        # edge to edge from a fast track on the same layer (three times the gap)
EDGE = 0.5          # copper to board edge (board setting)
W_, H_ = 74.0, 72.0
HOLES = [(3.5, 10.5), (70.5, 3.5), (3.5, 68.5), (70.5, 68.5), (23.0, 68.3)]   # mech.HOLES
CHIP = None         # U1's courtyard, from CRIT.json: no new via under the chip
MM = pcbnew.ToMM
LIB = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), "astar.so"))
LIB.astar.restype = ctypes.c_int64
FAST = set()           # the brief's list for the 0.3 mm spacing and right-angle crossings
for a in ("/DSI_CLK", "/DSI_D0", "/DSI_D1", "/ETH_TX", "/ETH_RX"):
    FAST |= {a + "_P", a + "_N"}
for a in ("/USBC", "/USBC_CONN", "/ACC_USB"):
    FAST |= {a + "_DP", a + "_DN"}
FAST |= {"/SDIO_CLK", "/SDIO_CMD", "/SDIO_D0", "/SDIO_D1", "/SDIO_D2", "/SDIO_D3"}
FAST |= {"/wifi/" + n[1:] + "_C5" for n in list(FAST) if n.startswith("/SDIO")}
FAST |= {"/RMII_REF_CLK", "/ethernet/PHY_CLKO"}      # ETH_REFCLK_ALT is one of the routes: static while R508 is unfitted
NEAR = 6.0             # cost factor of a step closer than FASTSP to a fast track (allowed for short runs only)
IMP = ("/DSI", "/CSI", "/RMII", "/ETH_", "/ethernet/PHY_", "/SDIO", "/wifi/SDIO", "/USBC_D", "/USBC_CONN", "/ACC_USB")
DIRS = [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)]     # (dj, di); k -> angle 45k deg (y down)


def items(board):
    """[(net, 'F'|'B'|'FB', kind, geometry)]  seg (x0,y0,x1,y1,half) | rect (x0,y0,x1,y1) | circ (x,y,r)"""
    out = []
    for t in board.GetTracks():
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            out.append((n, "FB", "circ", (MM(t.GetPosition().x), MM(t.GetPosition().y), MM(t.GetWidth(pcbnew.F_Cu)) / 2)))
        else:
            lay = {pcbnew.F_Cu: "F", pcbnew.B_Cu: "B", pcbnew.In2_Cu: "I"}.get(t.GetLayer())     # I: stops vias only
            if lay:
                s, e = t.GetStart(), t.GetEnd()
                out.append((n, lay, "seg", (MM(s.x), MM(s.y), MM(e.x), MM(e.y), MM(t.GetWidth()) / 2)))
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:      # hole: 0.25 mm hole clearance to copper
                out.append(("__hole", "FB", "circ", (MM(p.GetPosition().x), MM(p.GetPosition().y), MM(p.GetDrillSize().x) / 2 + 0.16)))
                continue
            lays = ("F" if p.IsOnLayer(pcbnew.F_Cu) else "") + ("B" if p.IsOnLayer(pcbnew.B_Cu) else "")
            if not lays:
                continue
            bb = p.GetBoundingBox()
            if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
                out.append((p.GetNetname(), lays, "circ", (MM(p.GetPosition().x), MM(p.GetPosition().y), MM(p.GetSize().x) / 2)))
            else:
                out.append((p.GetNetname(), lays, "rect", (MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom()))))
    return out


def yards(board):
    """{ref: courtyard box on F} of the parts on the front."""
    out = {}
    for fp in board.GetFootprints():
        if fp.GetLayer() != pcbnew.F_Cu:
            continue
        bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        if bb.GetWidth() > 0:
            out[fp.GetReference()] = (MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom()))
    return out


class Grid:
    def __init__(self, box):
        self.x0, self.y0 = box[0], box[1]
        self.nx, self.ny = int(round((box[2] - box[0]) / G)) + 1, int(round((box[3] - box[1]) / G)) + 1
        self.X = self.x0 + np.arange(self.nx) * G
        self.Y = self.y0 + np.arange(self.ny) * G

    def region(self, kind, g, infl):
        if kind == "circ":
            x, y, r = g
            bx = (x - r - infl, y - r - infl, x + r + infl, y + r + infl)
        elif kind == "rect":
            bx = (g[0] - infl, g[1] - infl, g[2] + infl, g[3] + infl)
        else:
            x0, y0, x1, y1, h = g
            bx = (min(x0, x1) - h - infl, min(y0, y1) - h - infl, max(x0, x1) + h + infl, max(y0, y1) + h + infl)
        i0, i1 = max(0, int(math.floor((bx[0] - self.x0) / G))), min(self.nx, int(math.ceil((bx[2] - self.x0) / G)) + 1)
        j0, j1 = max(0, int(math.floor((bx[1] - self.y0) / G))), min(self.ny, int(math.ceil((bx[3] - self.y0) / G)) + 1)
        if i0 >= i1 or j0 >= j1:
            return None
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
        return j0, j1, i0, i1, m

    def stamp(self, arr, kind, g, infl, val=True):
        r = self.region(kind, g, infl)
        if r:
            j0, j1, i0, i1, m = r
            arr[j0:j1, i0:i1] |= m

    def cell(self, x, y):
        return int(round((y - self.y0) / G)), int(round((x - self.x0) / G))

    def xy(self, j, i):
        return (round(self.x0 + i * G, 4), round(self.y0 + j * G, 4))


def snap(box):
    b = (max(0.0, box[0]), max(0.0, box[1]), min(W_, box[2]), min(H_, box[3]))
    return (math.floor(b[0] / G) * G, math.floor(b[1] / G) * G, math.ceil(b[2] / G) * G, math.ceil(b[3] / G) * G)


OW = 0.05            # half width of the other route (0.1 mm); the check runs both ways, so a wider one is caught
CLR_S = 0.094         # between routes of this session (0.09 board rule + slack)
GW = Grid((0, 0, W_, H_))       # global grid for the congestion maps


class Job:
    def __init__(self, job):
        self.job, self.net, self.w = job, job["net"], job["w"]
        self.route, self.bad, self.cells, self.vcells = None, False, [], []

    def free(self):
        for a in ("tr", "vb", "mask", "mask2", "pen", "A", "B", "gr"):
            self.__dict__.pop(a, None)

    def build(self, its, yd, crit, pads):
        job = self.job
        box = snap(job["box"])
        self.gr = gr = Grid(box)
        self.oj, self.oi = int(round(box[1] / G)), int(round(box[0] / G))
        w, net = self.w, self.net
        hw = w / 2
        ny, nx = gr.ny, gr.nx
        tr = self.tr = {"F": np.zeros((ny, nx), bool), "B": np.zeros((ny, nx), bool)}
        vb = self.vb = np.zeros((ny, nx), bool)
        self.mask = {"F": np.full((ny, nx), 255, np.uint8), "B": np.full((ny, nx), 255, np.uint8)}     # allowed steps
        self.mask2 = {"F": np.full((ny, nx), 255, np.uint8), "B": np.full((ny, nx), 255, np.uint8)}    # steps at full price
        XX, YY = np.meshgrid(gr.X, gr.Y)
        # board edge with its rounded corners, screw holes
        for arr, c in ((tr["F"], EDGE + hw), (tr["B"], EDGE + hw), (vb, EDGE + VR)):
            arr |= (XX < c) | (YY < c) | (XX > W_ - c) | (YY > H_ - c)
            for cx, cy, sx, sy in ((2, 2, -1, -1), (W_ - 2, 2, 1, -1), (2, H_ - 2, -1, 1), (W_ - 2, H_ - 2, 1, 1)):
                arr |= ((XX - cx) * sx > 0) & ((YY - cy) * sy > 0) & (np.hypot(XX - cx, YY - cy) > 2 - c)
        for hx, hy in HOLES:
            for arr, c in ((tr["F"], hw), (tr["B"], hw), (vb, VR)):
                gr.stamp(arr, "circ", (hx, hy, 3.0), c)
        self.pen = {"F": np.ones((ny, nx), np.float32), "B": np.ones((ny, nx), np.float32)}
        for n, lays, kind, g in its:
            if n == net and n != "":
                continue
            fast = n in FAST and kind == "seg"
            if n.startswith(IMP) or fast:
                c, mg = CLR_I, MARGIN
            elif n in ("GND", "3V3", "__hole"):     # plane fan-out: pcb.py's planner wants 0.1 mm from tracks
                c, mg = CLR, MARGIN
            else:                                    # other signals: the board rule, 0.09 mm
                c, mg = job.get("clr", 0.09), job.get("margin", 0.004)
            for L in lays:
                if L == "I":
                    continue
                gr.stamp(tr[L], kind, g, c + hw + mg)
                if fast:
                    r = gr.region(kind, g, FASTSP + hw + MARGIN)
                    if r:
                        j0, j1, i0, i1, m = r
                        self.pen[L][j0:j1, i0:i1][m] = NEAR
            gr.stamp(vb, kind, g, (FASTSP if fast else c) + VR + mg)
            if fast and lays != "I":        # crossing on the other layer: only at a right angle (In2.Cu lies between two planes)
                x0, y0, x1, y1, h = g
                if math.hypot(x1 - x0, y1 - y0) < 1e-6:
                    continue
                ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
                kp = int(round(ang / 45)) % 8                   # parallel to the fast track: never
                kq = (kp + 2) % 8                               # at a right angle: full price; 45 degrees: dearer
                hard = np.uint8(255 & ~((1 << kp) | (1 << ((kp + 4) % 8))))
                soft = np.uint8((1 << kq) | (1 << ((kq + 4) % 8)))
                other = "B" if lays == "F" else "F"
                r = gr.region("seg", g, hw)          # where the copper overlaps (region adds the half width h)
                if r:
                    j0, j1, i0, i1, m = r
                    sub = self.mask[other][j0:j1, i0:i1]
                    sub[m] &= hard
                    sub = self.mask2[other][j0:j1, i0:i1]
                    sub[m] &= soft
        for n, lays, kind, g in its:          # no via inside a pad of its own net either (via in pad)
            if kind == "rect" and n == net:
                gr.stamp(vb, "rect", g, VR * 0.75)
        self.own_vias = [g[:2] for n, lays, kind, g in its if n == net and kind == "circ" and lays == "FB"]
        for x, y in self.own_vias:    # hole to hole 0.25 mm: a new via of the net stands on one or 0.45 mm away
            gr.stamp(vb, "circ", (x, y, 0.0), 0.46)
        for b in crit["NO_B"]:
            gr.stamp(tr["B"], "rect", b, hw + 0.01)
            gr.stamp(vb, "rect", b, VR + 0.01)
        for b in crit["NO_F"]:
            gr.stamp(tr["F"], "rect", b, hw + 0.01)
        for lay, b in crit.get("NO_TRACK", []):
            if lay[0] in "FB":
                gr.stamp(tr[lay[0]], "rect", b, hw + 0.01)
        for b in crit.get("NO_VIA", []):
            gr.stamp(vb, "rect", b, VR + 0.01)
        for lay, zn, b in crit["ZONES"]:
            if zn != net:
                gr.stamp(vb, "rect", b, VR + 0.05)
        gr.stamp(vb, "rect", crit["CHIP"], 0.0)
        for b in job.get("keep", []):
            for l in (b[4] if len(b) > 4 else "FB"):
                gr.stamp(tr[l], "rect", b[:4], hw)
            gr.stamp(vb, "rect", b[:4], VR)
        for b in job.get("novia", []):
            gr.stamp(vb, "rect", b, VR)
        self.layers = job.get("layers", ["F", "B"])
        # F.Cu under another part's courtyard costs more
        ends = {t[1] for side in ("a", "b") for t in job[side].get("island", []) if t[0] == "pad"} | \
               ({job[side]["pad"][0] for side in ("a", "b") if "pad" in job[side]})
        for ref, b in yd.items():
            if ref not in ends:
                r = gr.region("rect", b, 0.0)
                if r:
                    j0, j1, i0, i1, m = r
                    sub = self.pen["F"][j0:j1, i0:i1]
                    sub[m] = np.maximum(sub[m], 2.0)
        self.A = self.term(job["a"], pads)
        self.B = self.term(job["b"], pads)
        return self

    def term(self, t, pads):
        gr, w = self.gr, self.w
        hw = w / 2
        parts = [["pad"] + list(t["pad"])] if "pad" in t else t["island"]
        cells = set()
        for p in parts:
            if p[0] == "pad":
                rect, lays, rnd = pads[(p[1], str(p[2]))]
                for L in lays:
                    m = np.zeros((gr.ny, gr.nx), bool)
                    if rnd:
                        r = (rect[2] - rect[0]) / 2
                        gr.stamp(m, "circ", ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2, r), -hw - 0.05)
                        free = m
                    else:
                        if min(rect[2] - rect[0], rect[3] - rect[1]) > w + 0.04:
                            gr.stamp(m, "rect", rect, -hw - 0.005)
                            free = m
                        else:
                            gr.stamp(m, "rect", rect, 0.0)
                            free = m & ~self.tr[L]
                            if not free.any():
                                j, i = gr.cell((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)
                                if 0 <= j < gr.ny and 0 <= i < gr.nx:
                                    free = np.zeros_like(m)
                                    free[j, i] = True
                    for j, i in zip(*np.nonzero(free)):
                        cells.add((j, i, L))
                        self.tr[L][j, i] = False
            elif p[0] == "seg":
                L, x0, y0, x1, y1, h = p[1:]
                m = np.zeros((gr.ny, gr.nx), bool)
                gr.stamp(m, "seg", (x0, y0, x1, y1, 0.0), max(h - 0.005, 0.03))
                inner = np.zeros_like(m)
                if h - hw > 0.01:
                    gr.stamp(inner, "seg", (x0, y0, x1, y1, 0.0), h - hw - 0.005)
                ok = (m & ~self.tr[L]) | inner
                for j, i in zip(*np.nonzero(ok)):
                    cells.add((j, i, L))
                    self.tr[L][j, i] = False
            else:
                x, y, r = p[1:]
                for L in ("B" if p[0] == "viaB" else "FB"):
                    m = np.zeros((gr.ny, gr.nx), bool)
                    gr.stamp(m, "circ", (x, y, 0.0), r - 0.01)
                    inner = np.zeros_like(m)
                    if r - hw > 0.01:
                        gr.stamp(inner, "circ", (x, y, 0.0), r - hw - 0.005)
                    ok = (m & ~self.tr[L]) | inner
                    for j, i in zip(*np.nonzero(ok)):
                        cells.add((j, i, L))
                        self.tr[L][j, i] = False
        return cells


def run(board_path, crit_path, jobs_path, out_path, passes):
    board = pcbnew.LoadBoard(board_path)
    crit = json.load(open(crit_path))
    pads = {}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            lays = ("F" if p.IsOnLayer(pcbnew.F_Cu) else "") + ("B" if p.IsOnLayer(pcbnew.B_Cu) else "")
            pads[(fp.GetReference(), p.GetNumber())] = ((MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom())), lays,
                                                        p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE)
    its = items(board)
    yd = yards(board)
    jobs = [Job(j) for j in json.load(open(jobs_path))]
    occ = {"F": np.zeros((GW.ny, GW.nx), np.int16), "B": np.zeros((GW.ny, GW.nx), np.int16)}
    vocc = np.zeros((GW.ny, GW.nx), np.int16)
    hist = {"F": np.zeros((GW.ny, GW.nx), np.float32), "B": np.zeros((GW.ny, GW.nx), np.float32)}
    zones = {}
    pres = 0.5
    best = None
    for it in range(passes):
        for k, jb in enumerate(jobs):
            if it > 0 and jb.route is not None and "fail" not in jb.route and not jb.bad and it % 1000 != 0:
                continue        # keep a route that conflicts with nothing (every third pass all are routed again)
            for (a, j0, j1, i0, i1, m) in zones.pop(k, []):
                (vocc if a == "V" else occ[a])[j0:j1, i0:i1] -= m
            same = [q for q, o in enumerate(jobs) if o.net == jb.net and q != k]
            jb.build(its, yd, crit, pads)
            for q in same:          # the same net's vias of the other jobs: the same rule
                if jobs[q].route and "vias" in jobs[q].route:
                    for _, x, y in jobs[q].route["vias"]:
                        jb.gr.stamp(jb.vb, "circ", (x, y, 0.0), 0.46)
            r = astar(jb, occ, vocc, hist, pres, [zones.get(q, []) for q in same])
            jb.free()
            jb.route = r
            print(f"  {jb.job['name']}: " + (r["fail"] if "fail" in r else f"{len(r['vias'])} vias"), file=sys.stderr, flush=True)
            if "fail" in r:
                continue
            zs = []
            for net, lay, w, pts in r["tracks"]:
                for a, b in zip(pts, pts[1:]):
                    g = (a[0], a[1], b[0], b[1], w / 2)
                    ow = 0.1 if w > 0.14 else OW        # two wide routes: the check has to see both widths
                    cs = CLR_I + MARGIN if net.startswith(IMP) else CLR_S     # impedance classes: 0.1 mm
                    for kind, L, infl in ((lay[0], lay[0], ow + cs), ("V", None, VR + cs)):
                        rg = GW.region("seg", g, infl)
                        if rg:
                            zs.append((kind,) + rg)
            for net, x, y in r["vias"]:
                g = (x, y, VR)
                cs = CLR_I + MARGIN if net.startswith(IMP) else CLR_S
                for L in "FB":
                    rg = GW.region("circ", g, OW + cs)
                    if rg:
                        zs.append((L,) + rg)
                rg = GW.region("circ", g, VR + cs)
                if rg:
                    zs.append(("V",) + rg)
            for (a, j0, j1, i0, i1, m) in zs:
                (vocc if a == "V" else occ[a])[j0:j1, i0:i1] += m
            zones[k] = zs
        bad, fails = 0, [jb.job["name"] for jb in jobs if "fail" in jb.route]
        for k, jb in enumerate(jobs):
            jb.bad = False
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
                    jb.bad = True
                    hist[L][j, i] += 1.0
            for (j, i) in jb.vcells:
                o = vocc[j, i] - sum(int(m[j - j0, i - i0]) for (j0, j1, i0, i1, m) in mine.get("V", []) if j0 <= j < j1 and i0 <= i < i1)
                if o > 0:
                    bad += 1
                    jb.bad = True
                    for L in "FB":
                        hist[L][j, i] += 1.0
        # a job in conflict is routed again, and so is every job it conflicts with (they share the cells)
        print(f"pass {it}: {bad} conflicting cells, {len(fails)} failed {fails}; in conflict: "
              f"{[jb.job['name'] for jb in jobs if jb.bad]}", file=sys.stderr, flush=True)
        if best is None or (len(fails), bad) < best[0]:
            best = ((len(fails), bad), {jb.job["name"]: jb.route for jb in jobs})
            json.dump(best[1], open(out_path, "w"))
        if bad == 0 and not fails:
            break
        pres *= float(os.environ.get("PRES", "1.8"))


def astar(jb, occ, vocc, hist, pres, same_zones):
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
    fc = jb.job.get("fcost", 1.25)
    cost = {L: (1 + hist[L][sl]) * (1 + pres * np.maximum(oc[L], 0)) * jb.pen[L] * (fc if L == "F" else 1.0) for L in "FB"}
    vcost = (1 + hist["F"][sl] + hist["B"][sl]) * (1 + pres * np.maximum(vo, 0)) * jb.job.get("via", 1.0) / G
    A = {c for c in jb.A if c[2] in jb.layers}
    B = {c for c in jb.B if c[2] in jb.layers}
    if not A or not B:
        jb.cells, jb.vcells = [], []
        return {"fail": "empty terminal"}
    ny, nx = gr.ny, gr.nx
    c8 = lambda a: np.ascontiguousarray(a, np.uint8)
    c32 = lambda a: np.ascontiguousarray(a, np.float32)
    ta = np.zeros((ny, nx), np.uint8)
    tb = np.zeros((ny, nx), np.uint8)
    for (j, i, L) in A:
        ta[j, i] |= 1 if L == "F" else 2
    for (j, i, L) in B:
        tb[j, i] |= 1 if L == "F" else 2
    arrs = [c8(jb.tr["F"]), c8(jb.tr["B"]), c8(jb.mask["F"]), c8(jb.mask["B"]), c8(jb.mask2["F"]), c8(jb.mask2["B"]), c8(jb.vb),
            c32(cost["F"]), c32(cost["B"]), c32(vcost), ta, tb]
    lay = (1 if "F" in jb.layers else 0) | (2 if "B" in jb.layers else 0)
    out = np.zeros(400000, np.int64)
    ns = ctypes.c_int64(0)
    P = lambda a: a.ctypes.data_as(ctypes.c_void_p)
    ln = LIB.astar(ny, nx, *[P(a) for a in arrs], lay, ctypes.c_float(jb.job.get("turn", 0.3)),
                   ctypes.c_float(jb.job.get("hweight", 1.0)), ctypes.c_int64(jb.job.get("limit", 40_000_000)),
                   P(out), ctypes.c_int64(len(out)), ctypes.byref(ns))
    n = ns.value
    goal = None if ln <= 0 else True
    N = ny * nx
    path = []
    for s in out[:max(ln, 0)][::-1]:
        s = int(s)
        c, ld = s % N, s // N
        path.append((c // nx, c % nx, "FB"[ld // 10], ld % 10))
    if goal is None:
        jb.cells, jb.vcells = [], []
        return {"fail": f"no path ({n} states)"}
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
    return {"tracks": tracks, "vias": vias, "states": n}


def simplify(pts):
    out = [pts[0]]
    for k in range(1, len(pts) - 1):
        a, b, c = out[-1], pts[k], pts[k + 1]
        if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9:
            out.append(b)
    out.append(pts[-1])
    return out


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 20)
