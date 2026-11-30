"""python3 measure.py BEFORE AFTER: pad-edge distance U1 supply pin -> its capacitors (pcb.decoupling()), R216/R217."""
import sys, math, pcbnew
sys.path.insert(0, 'tools')
import pcb
MM = pcbnew.ToMM
def boxes(path):
    b = pcbnew.LoadBoard(path)
    out = {}
    for fp in b.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            out[(fp.GetReference(), p.GetNumber())] = (MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom()), p.GetNetname())
    return out
def gap(a, c):
    dx = max(a[0] - c[2], c[0] - a[2], 0); dy = max(a[1] - c[3], c[1] - a[3], 0)
    return math.hypot(dx, dy)
def d(B, pin, ref):
    u = B[("U1", pin)]
    return min(gap(u, v) for (r, n), v in B.items() if r == ref and v[4] == u[4])
bef, aft = boxes(sys.argv[1]), boxes(sys.argv[2])
dec = pcb.decoupling()
vals = {fp.GetReference(): fp.GetValue() for fp in pcbnew.LoadBoard(sys.argv[2]).GetFootprints()}
for c, pin in sorted(dec.items(), key=lambda kv: (int(kv[1]), kv[0])):
    print(f"pin {pin:>3} {aft[('U1', pin)][4]:22s} {c:5s} {vals[c]:12s} before {d(bef, pin, c):6.2f}  after {d(aft, pin, c):6.2f}")
for r, pin in (("R216", "34"), ("R217", "48")):
    print(f"pin {pin:>3} {r} before {d(bef, pin, r):6.2f} after {d(aft, pin, r):6.2f}")
