"""Copper islands of a net on a pcbnew board (pads, tracks, vias joined by touching copper) and the mapping of a
DRC 'unconnected_items' item to its island. Tracks of every copper layer join (through vias only); island() gives
the F.Cu and B.Cu pieces, which is where the grid router can start."""
import math, re
import pcbnew

MM = pcbnew.ToMM


def seg_dist(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    l2 = vx * vx + vy * vy
    t = 0 if l2 < 1e-12 else max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / l2))
    return math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy)


def seg_seg(a, b, c, d):
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cross(c, d, a), cross(c, d, b), cross(a, b, c), cross(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(seg_dist(a, c, d), seg_dist(b, c, d), seg_dist(c, a, b), seg_dist(d, a, b))


class Net:
    def __init__(self, board, name):
        self.name = name
        self.pads, self.segs, self.vias = [], [], []     # pads: (ref, num, pad); segs: (L, a, b, half); vias: (x, y, r)
        for fp in board.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() == name:
                    self.pads.append((fp.GetReference(), p.GetNumber(), p))
        for t in board.GetTracks():
            if t.GetNetname() != name:
                continue
            if t.GetClass() == "PCB_VIA":
                self.vias.append((MM(t.GetPosition().x), MM(t.GetPosition().y), MM(t.GetWidth(pcbnew.F_Cu)) / 2))
            else:
                L = {pcbnew.F_Cu: "F", pcbnew.B_Cu: "B"}.get(t.GetLayer(), board.GetLayerName(t.GetLayer()))
                self.segs.append((L, (MM(t.GetStart().x), MM(t.GetStart().y)), (MM(t.GetEnd().x), MM(t.GetEnd().y)), MM(t.GetWidth()) / 2))
        n = len(self.pads) + len(self.segs) + len(self.vias)
        par = list(range(n))

        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i

        def join(i, j):
            par[find(i)] = find(j)
        P, S = len(self.pads), len(self.segs)
        for i, (L, a, b, h) in enumerate(self.segs):
            for j in range(i + 1, S):
                L2, c, d, h2 = self.segs[j]
                if L == L2 and seg_seg(a, b, c, d) < h + h2 - 1e-4:
                    join(P + i, P + j)
            for k, (x, y, r) in enumerate(self.vias):
                if seg_dist((x, y), a, b) < r + h - 1e-4:
                    join(P + i, P + S + k)
            for k, (_, _, p) in enumerate(self.pads):
                lay = pcbnew.F_Cu if L == "F" else pcbnew.B_Cu if L == "B" else board.GetLayerID(L)
                if p.IsOnLayer(lay) and any(p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(q[0]), pcbnew.FromMM(q[1])), 0, lay) for q in (a, b)):
                    join(P + i, k)
        for k, (x, y, r) in enumerate(self.vias):
            for k2 in range(k + 1, len(self.vias)):
                x2, y2, r2 = self.vias[k2]
                if math.hypot(x - x2, y - y2) < r + r2:
                    join(P + S + k, P + S + k2)
            for j, (_, _, p) in enumerate(self.pads):
                if (p.IsOnLayer(pcbnew.F_Cu) or p.IsOnLayer(pcbnew.B_Cu)) and p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)), 0, pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu):
                    join(P + S + k, j)
        self.root = [find(i) for i in range(n)]

    def island_of(self, desc, x, y):
        """Index (root) of the island of a DRC item text at (x, y)."""
        P, S = len(self.pads), len(self.segs)
        m = re.match(r"(?:PTH |SMD |NPTH )?[Pp]ad (\S+) .*of (\S+)", desc)
        if m:
            num, ref = m.group(1), m.group(2)
            for k, (r, n, _) in enumerate(self.pads):
                if r == ref and n == num:
                    return self.root[k]
            raise KeyError(desc)
        if desc.startswith("Track"):
            L = "F" if "on F.Cu" in desc else "B"
            best = min(range(S), key=lambda i: (self.segs[i][0] != L, min(math.dist((x, y), self.segs[i][1]), math.dist((x, y), self.segs[i][2]))))
            return self.root[P + best]
        if desc.startswith("Via"):
            best = min(range(len(self.vias)), key=lambda k: math.dist((x, y), self.vias[k][:2]))
            return self.root[P + S + best]
        raise KeyError(desc)

    def island(self, root):
        """Terminal description: [["pad", ref, num] | ["seg", L, x0, y0, x1, y1, half] | ["via", x, y, r]]."""
        P, S = len(self.pads), len(self.segs)
        out = []
        for i, r in enumerate(self.root):
            if r != root:
                continue
            if i < P:
                out.append(["pad", self.pads[i][0], self.pads[i][1]])
            elif i < P + S:
                L, a, b, h = self.segs[i - P]
                if L in "FB":
                    out.append(["seg", L, a[0], a[1], b[0], b[1], h])
            else:
                out.append(["via"] + list(self.vias[i - P - S]))
        return out

    def roots(self):
        return sorted(set(self.root))
