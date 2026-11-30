"""Scripted routes for the critical nets: waypoints in, locked tracks and vias out.

`tools/critical.py` describes each critical net as waypoints; this module turns them into 45-degree polylines,
coupled pairs and length-tuning meanders, collects them in a `Plan` and puts that on a board as locked items, so
the autorouter routes everything else around them. Coordinates are board millimetres, y down.
Self-check: `python3 tools/route.py`.
"""
import json
import math

EPS = 1e-9


def length(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def leg(a, b, diag_first=False):
    """a to b with one axis-parallel and one 45-degree segment."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    if abs(dx) < EPS or abs(dy) < EPS or abs(abs(dx) - abs(dy)) < EPS:
        return [a, b]
    d = min(abs(dx), abs(dy))
    step = (math.copysign(d, dx), math.copysign(d, dy))
    mid = (a[0] + step[0], a[1] + step[1]) if diag_first else (b[0] - step[0], b[1] - step[1])
    return [a, mid, b]


def walk(pts, diag_first=False):
    """Joins waypoints with `leg`."""
    out = [pts[0]]
    for b in pts[1:]:
        out += leg(out[-1], b, diag_first)[1:]
    return clean(out)


def clean(pts):
    """Without points that repeat. Points on a straight line stay: they mark where a bump or a meander goes."""
    out = [pts[0]]
    for p in pts[1:]:
        if math.dist(out[-1], p) > 1e-6:
            out.append(p)
    return out


def offset(pts, s):
    """The polyline moved sideways by s, mitred at the corners. s > 0 is to the left of travel as seen on the
    board (y down): north of a line that runs east."""
    def shifted(a, b):
        d = math.dist(a, b)
        nx, ny = (b[1] - a[1]) / d * s, -(b[0] - a[0]) / d * s
        return (a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny)
    lines = [shifted(a, b) for a, b in zip(pts, pts[1:])]
    out = [lines[0][0]]
    for (a, b), (c, d) in zip(lines, lines[1:]):
        r, q = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
        den = r[0] * q[1] - r[1] * q[0]
        if abs(den) < EPS:
            out.append(b)
            continue
        t = ((c[0] - a[0]) * q[1] - (c[1] - a[1]) * q[0]) / den
        out.append((a[0] + t * r[0], a[1] + t * r[1]))
    out.append(lines[-1][1])
    return out


def pair(centre, pitch):
    """(left, right) lines of a coupled pair around a centre line; pitch = track width + gap."""
    return offset(centre, pitch / 2), offset(centre, -pitch / 2)


def meander(a, b, extra, side, amp=2.5, c=0.3, flat=0.4, gap=0.2):
    """a to b (any direction) with U-shaped detours to `side` (+1 left, -1 right, as in `offset`) that add
    `extra` to the length. Corners are 45-degree chamfers of c; the two legs of a U are 2c + flat apart and two Us
    `gap` apart, so that every corner is 45 degrees and a pair drawn round this line keeps its two lines equal.
    One U of depth A adds 2A - 4c(2 - sqrt 2) and takes 4c + flat of the run; the Us sit in the middle of a-b."""
    if extra < 1e-6:
        return [a, b]
    d = math.dist(a, b)
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    v = (u[1] * side, -u[0] * side)
    loss, base = 4 * c * (2 - math.sqrt(2)), 4 * c + flat
    n = max(1, math.ceil(extra / (2 * amp - loss)))
    depth = (extra / n + loss) / 2
    run = n * base + (n - 1) * gap
    if depth < 2 * c or run > d:
        raise ValueError(f"meander: {extra:.3f} mm does not fit in {d:.3f} mm (n={n}, depth={depth:.3f})")
    at = lambda s, h: (a[0] + u[0] * s + v[0] * h, a[1] + u[1] * s + v[1] * h)
    out, s = [a], (d - run) / 2
    for _ in range(n):
        out += [at(s, 0), at(s + c, c), at(s + c, depth - c), at(s + 2 * c, depth), at(s + 2 * c + flat, depth),
                at(s + 3 * c + flat, depth - c), at(s + 3 * c + flat, c), at(s + base, 0)]
        s += base + gap
    return clean(out + [b])


def bump(a, b, extra, side, c=None):
    """a to b with one small trapezoid to `side` that adds `extra`: the skew fix of the shorter line of a pair."""
    if extra < 1e-6:
        return [a, b]
    h = extra / (2 * (math.sqrt(2) - 1))
    d = math.dist(a, b)
    f = h if c is None else c
    if 2 * h + f > d:
        raise ValueError(f"bump: {extra:.3f} mm does not fit in {d:.3f} mm")
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    v = (u[1] * side, -u[0] * side)
    at = lambda s, k: (a[0] + u[0] * s + v[0] * k, a[1] + u[1] * s + v[1] * k)
    s = (d - 2 * h - f) / 2
    return [a, at(s, 0), at(s + h, h), at(s + h + f, h), at(s + 2 * h + f, 0), b]


class Plan:
    """Tracks (net, layer, width, points) and vias (net, x, y, diameter, drill) of the scripted routes."""

    def __init__(self, tracks=None, vias=None):
        self.tracks, self.vias = tracks or [], vias or []

    def track(self, net, layer, width, pts):
        pts = clean([(round(x, 4), round(y, 4)) for x, y in pts])
        self.tracks.append((net, layer, width, pts))
        return length(pts)

    def via(self, net, x, y, dia=0.45, drill=0.2):
        self.vias.append((net, round(x, 4), round(y, 4), dia, drill))

    def segments(self):
        for net, layer, width, pts in self.tracks:
            for a, b in zip(pts, pts[1:]):
                yield net, layer, width, a, b

    def near(self, x, y, r, layer=None):
        """True if a disc of radius r at (x, y) comes within 0.1 mm of a track (on `layer`, or any) or a via."""
        for net, lay, width, a, b in self.segments():
            if layer in (None, lay) and seg_dist((x, y), a, b) < r + width / 2 + 0.1:
                return True
        return any(math.hypot(x - vx, y - vy) < r + dia / 2 + 0.1 for _, vx, vy, dia, _ in self.vias)

    def keepouts(self, margin=0.35, step=0.5):
        """Rectangles (x0, y0, x1, y1) over the F.Cu tracks and all vias: no part is placed there."""
        out = []
        for net, layer, width, a, b in self.segments():
            if layer != "F.Cu":
                continue
            n = max(1, math.ceil(math.dist(a, b) / step))
            m = margin + width / 2
            for i in range(n):
                (x0, y0), (x1, y1) = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in (i, i + 1)]
                out.append((min(x0, x1) - m, min(y0, y1) - m, max(x0, x1) + m, max(y0, y1) + m))
        out += [(x - dia / 2 - margin, y - dia / 2 - margin, x + dia / 2 + margin, y + dia / 2 + margin)
                for _, x, y, dia, _ in self.vias]
        return out

    def dump(self, path):
        path.write_text(json.dumps({"tracks": self.tracks, "vias": self.vias}))

    @classmethod
    def load(cls, path):
        d = json.loads(path.read_text())
        return cls([(n, l, w, [tuple(p) for p in pts]) for n, l, w, pts in d["tracks"]], [tuple(v) for v in d["vias"]])

    def apply(self, board):
        """Adds the plan to a pcbnew board as locked items; what is already there is not added twice."""
        import pcbnew
        iu = pcbnew.FromMM
        P = lambda p: pcbnew.VECTOR2I(iu(p[0]), iu(p[1]))
        have = set()
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA":
                have.add((t.GetPosition().x, t.GetPosition().y))
            else:
                s, e = t.GetStart(), t.GetEnd()
                have.add((t.GetLayer(), min((s.x, s.y), (e.x, e.y)), max((s.x, s.y), (e.x, e.y))))
        added = 0
        for net, layer, width, a, b in self.segments():
            s, e, lay = P(a), P(b), board.GetLayerID(layer)
            key = (lay, min((s.x, s.y), (e.x, e.y)), max((s.x, s.y), (e.x, e.y)))
            if key in have or (s.x, s.y) == (e.x, e.y):
                continue
            have.add(key)
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(s), t.SetEnd(e), t.SetWidth(iu(width)), t.SetLayer(lay)
            t.SetNet(net_of(board, net)), t.SetLocked(True)
            board.Add(t)
            added += 1
        for net, x, y, dia, drill in self.vias:
            p = P((x, y))
            if (p.x, p.y) in have:
                continue
            have.add((p.x, p.y))
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(p), v.SetViaType(pcbnew.VIATYPE_THROUGH), v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetWidth(iu(dia)), v.SetDrill(iu(drill)), v.SetNet(net_of(board, net)), v.SetLocked(True)
            board.Add(v)
            added += 1
        return added


def net_of(board, name):
    net = board.FindNet(name)
    if net is None:
        raise SystemExit(f"critical route: no net {name!r} on the board")
    return net


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 < EPS else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def seg_seg(a, b, c, d):
    """Distance between the segments a-b and c-d (0 if they cross)."""
    side = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
        return 0.0
    return min(seg_dist(a, c, d), seg_dist(b, c, d), seg_dist(c, a, b), seg_dist(d, a, b))


if __name__ == "__main__":
    near = lambda a, b: abs(a - b) < 1e-6
    assert walk([(0, 0), (3, 1)]) == [(0, 0), (2, 0), (3, 1)] and walk([(0, 0), (3, 1)], True) == [(0, 0), (1, 1), (3, 1)]
    assert walk([(0, 0), (1, 0), (1, 0), (2, 5)]) == [(0, 0), (1, 0), (1, 4), (2, 5)]
    # a line running east, moved to its left, is further north (smaller y)
    assert offset([(0, 0), (5, 0)], 0.5) == [(0.0, -0.5), (5.0, -0.5)]
    left, right = pair([(0, 0), (5, 0), (8, 3)], 0.2542)
    assert all(near(math.dist(p, q), 0.2542) for p, q in ((left[0], right[0]), (left[-1], right[-1])))
    # a 45-degree turn to the right: the left line is the outer one, longer by 2 * pitch * tan(22.5 degrees)
    assert near(length(left) - length(right), 2 * 0.2542 * math.tan(math.radians(22.5)))
    for extra in (0.9, 4.5, 9.6):
        m = meander((1, 1), (1, 9), extra, -1)
        assert near(length(m) - 8, extra) and m == walk(m), extra
        l, r = pair(m, 0.2542)
        assert near(length(l), length(r)), extra                # a pair round a meander stays matched
        assert all(x <= 1 + 1e-9 for x, _ in m)     # heading south, right of travel is west
    assert near(length(bump((0, 0), (3, 0), 0.21, 1)) - 3, 0.21)
    plan = Plan()
    plan.track("A", "F.Cu", 0.1, [(0, 0), (2, 0), (3, 1)])
    plan.via("A", 3, 1)
    assert plan.near(1, 0.2, 0.2) and not plan.near(1, 2, 0.2) and plan.near(3.3, 1, 0.1) and not plan.near(1, 0.2, 0.2, "B.Cu")
    assert len(plan.keepouts()) == 8
    assert seg_seg((0, 0), (2, 0), (1, -1), (1, 1)) == 0 and near(seg_seg((0, 0), (2, 0), (3, 1), (3, 5)), math.hypot(1, 1))
    print("route.py: self-check passed")
