#!/usr/bin/env python3
"""Second opinion on the track widths of the impedance-controlled nets: a 2D field calculation of the cross-section.

The widths in tools/critical.py are read off JLCPCB's impedance calculator for the stack-up JLC06121H-3313 (six
layers; the outer layers have the prepreg of the four-layer JLC04121H-3313, whose figures the outer widths are). This
solves Laplace's equation on the cross-section of the same track (finite differences, static, lossless) and
prints the impedance it finds, so that a typing error or a wrong layer in the calculator would show. It is a
calculation of a straight track far from everything else: no via, no bend, no connector, no loss, no tolerance
of the fabricator (+/-10 %). What the solder mask is like on the real board is ASSUMED (see MASK).
The inner signal layer (In2.Cu) is a strip between two ground planes: on the core above it, pressed into the
prepreg below it.

Run from the repo root:  out/tools/cadenv/bin/python tools/check_impedance.py [--report FILE]
First it solves a strip whose impedance is known from Hammerstad and Jensen's formula (zero thickness, no mask),
and a strip between two planes against Cohn's formula.
"""
import argparse
import math
import pathlib
import sys

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.special import ellipk

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import route  # noqa: E402,F401  (critical imports it)
import critical  # noqa: E402

C0, ETA0 = 299792458.0, 376.730313668
# docs/reference/jlcpcb_impedance_JLC06121H-3313.png and tools/pcb.py STACKUP: outer copper, prepreg 3313 to the plane
H, T, ER = 0.0994, 0.035, 4.1
# In2.Cu: copper thickness; the core over it to In1.Cu and the prepreg 2116 under it to In3.Cu (height mm, dielectric constant)
T_IN, UP, DOWN = 0.0152, (0.35, 4.6), (0.1088, 4.16)
MASK = (0.02, 3.8)      # ASSUMED solder mask over track and laminate: thickness mm, dielectric constant
POUR = 0.3              # ground copper beside the track keeps this far (the .kicad_dru rule), mm
TOL = 0.10              # the fabricator's tolerance on the impedance


def solve(w, gap=None, t=T, mask=MASK, pour=None, er=ER, n=40):
    """Impedance in ohm of a track w mm wide (gap given: of a pair, differential) over a ground plane.
    n: grid cells in the dielectric height H."""
    d = H / n
    c = lambda mm: max(0, round(mm / d))
    wt, tt, g = max(1, c(w)), c(t), (c(gap) if gap is not None else 0)
    side = c(12 * H) + (c(pour) if pour else 0)
    span = wt if gap is None else 2 * wt + g
    nx, ny = span + 2 * side, n + tt + c(12 * H)
    xs = [side] if gap is None else [side, side + wt + g]
    eps = np.ones((ny, nx))                     # per cell; row 0 is the plane, y up
    eps[:n, :] = er
    if mask:
        mt = max(1, c(mask[0]))
        eps[n:n + mt, :] = mask[1]              # on the laminate
        for x in xs:                            # and over the track: on top and down its sides
            eps[n:n + tt + mt, max(0, x - mt):x + wt + mt] = mask[1]
    volt = np.full((ny + 1, nx + 1), np.nan)    # nodes; nan = free
    volt[0, :] = volt[-1, :] = 0
    volt[:, 0] = volt[:, -1] = 0
    for k, x in enumerate(xs):
        volt[n:n + tt + 1, x:x + wt + 1] = 1.0 if k == 0 else -1.0
    if pour:
        p = c(pour)
        volt[n:n + tt + 1, :xs[0] - p + 1] = 0
        volt[n:n + tt + 1, xs[-1] + wt + p:] = 0

    def cap(e):
        idx = np.arange((ny + 1) * (nx + 1)).reshape(ny + 1, nx + 1)
        pad = np.pad(e, 1, mode="edge")
        gh = (pad[:-1, 1:-1] + pad[1:, 1:-1]) / 2       # link node (i, j) - (i, j + 1): mean of the cells above and below
        gv = (pad[1:-1, :-1] + pad[1:-1, 1:]) / 2       # link node (i, j) - (i + 1, j)
        a, b, g_ = np.concatenate([idx[:, :-1].ravel(), idx[:-1, :].ravel()]), np.concatenate([idx[:, 1:].ravel(), idx[1:, :].ravel()]), \
            np.concatenate([gh.ravel(), gv.ravel()])
        A = sp.coo_matrix((np.concatenate([-g_, -g_, g_, g_]), (np.concatenate([a, b, a, b]), np.concatenate([b, a, a, b]))),
                          shape=(idx.size, idx.size)).tocsr()
        v = volt.ravel().copy()
        free = np.isnan(v)
        v[free] = 0
        v[free] = spsolve(A[free][:, free].tocsc(), -(A[free] @ v))
        return 8.8541878128e-12 * float(v @ (A @ v)) / (1 if gap is None else 2)    # F/m, of one line

    return (1 if gap is None else 2) / (C0 * math.sqrt(cap(eps) * cap(np.ones_like(eps))))


def solve_inner(w, gap=None, t=T_IN, up=UP, down=DOWN, n=32):
    """Impedance in ohm of a track w mm wide (gap given: of a pair, differential) between two planes: it lies on the
    laminate `up` and is pressed into the laminate `down`. n: grid cells in the height of `down`."""
    d = down[0] / n
    c = lambda mm: max(0, round(mm / d))
    wt, tt, g = max(1, c(w)), c(t), (c(gap) if gap is not None else 0)
    nu, side = c(up[0]), c(3 * (up[0] + down[0] + t))
    span = wt if gap is None else 2 * wt + g
    nx, ny = span + 2 * side, n + tt + nu
    xs = [side] if gap is None else [side, side + wt + g]
    eps = np.full((ny, nx), float(down[1]))     # per cell; row 0 is the lower plane, y up
    eps[n + tt:, :] = up[1]
    volt = np.full((ny + 1, nx + 1), np.nan)    # nodes; nan = free
    volt[0, :] = volt[-1, :] = 0
    volt[:, 0] = volt[:, -1] = 0
    for k, x in enumerate(xs):
        volt[n:n + tt + 1, x:x + wt + 1] = 1.0 if k == 0 else -1.0

    def cap(e):
        idx = np.arange((ny + 1) * (nx + 1)).reshape(ny + 1, nx + 1)
        pad = np.pad(e, 1, mode="edge")
        gh = (pad[:-1, 1:-1] + pad[1:, 1:-1]) / 2
        gv = (pad[1:-1, :-1] + pad[1:-1, 1:]) / 2
        a, b, g_ = np.concatenate([idx[:, :-1].ravel(), idx[:-1, :].ravel()]), np.concatenate([idx[:, 1:].ravel(), idx[1:, :].ravel()]), \
            np.concatenate([gh.ravel(), gv.ravel()])
        A = sp.coo_matrix((np.concatenate([-g_, -g_, g_, g_]), (np.concatenate([a, b, a, b]), np.concatenate([b, a, a, b]))),
                          shape=(idx.size, idx.size)).tocsr()
        v = volt.ravel().copy()
        free = np.isnan(v)
        v[free] = 0
        v[free] = spsolve(A[free][:, free].tocsc(), -(A[free] @ v))
        return 8.8541878128e-12 * float(v @ (A @ v)) / (1 if gap is None else 2)    # F/m, of one line

    return (1 if gap is None else 2) / (C0 * math.sqrt(cap(eps) * cap(np.ones_like(eps))))


def cohn(w, b, er):
    """Strip of zero thickness midway between two planes b apart (Cohn 1954, exact): 30 pi / sqrt(er) * K(k') / K(k)."""
    k = math.tanh(math.pi * w / (2 * b))
    return 30 * math.pi / math.sqrt(er) * ellipk(1 - k * k) / ellipk(k * k)


def hammerstad(u, er):
    """Microstrip of zero thickness, width / height = u (Hammerstad and Jensen 1980)."""
    a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    eeff = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    f = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
    return ETA0 / (2 * math.pi * math.sqrt(eeff)) * math.log(f / u + math.sqrt(1 + (2 / u) ** 2))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--report")
    args = ap.parse_args()
    out = []
    say = lambda s="": (print(s), out.append(s))
    say("Impedance cross-check, 2D static field calculation of the cross-section (not a measurement)")
    say(f"Stack-up JLCPCB JLC06121H-3313: track on F.Cu or B.Cu, {T} mm copper, {H} mm prepreg (dielectric constant {ER}) to the plane;")
    say(f"track on In2.Cu, {T_IN} mm copper, {UP[0]} mm core ({UP[1]}) to In1.Cu above, {DOWN[0]} mm prepreg ({DOWN[1]}) to In3.Cu below")
    worst = 0.0
    for u in (1.0, 1.5, 2.0):
        got, want = solve(u * H, t=0, mask=None), hammerstad(u, ER)
        worst = max(worst, abs(got / want - 1))
        say(f"method      strip {u:g} x height, no thickness, no mask: {got:6.2f} ohm, formula {want:6.2f} ohm, {100 * (got / want - 1):+.1f} %")
    for u in (0.3, 0.5, 0.8):
        b, er = 0.4, 4.3
        got, want = solve_inner(u * b, t=0, up=(b / 2, er), down=(b / 2, er), n=40), cohn(u * b, b, er)
        worst = max(worst, abs(got / want - 1))
        say(f"method      strip {u:g} x plane distance midway between two planes, no thickness: {got:6.2f} ohm, formula {want:6.2f} ohm, "
            f"{100 * (got / want - 1):+.1f} %")
    say(f"method      worst deviation from the formulas: {100 * worst:.1f} %")
    say()
    fail = 0
    for name, target, w, gap in (("50 ohm single (SDIO)", 50, critical.W50, None), ("90 ohm pair (USB)", 90, critical.W90, critical.GAP),
                                 ("100 ohm pair (MIPI, Ethernet)", 100, critical.W100, critical.GAP)):
        geo = f"{w} mm" + (f", gap {gap} mm" if gap else "")
        rows = [("bare, no mask", solve(w, gap, mask=None)), (f"mask {MASK[0]} mm, {MASK[1]} (assumed)", solve(w, gap)),
                (f"mask and ground copper at {POUR} mm", solve(w, gap, pour=POUR))]
        for k, (label, z) in enumerate(rows):
            ok = abs(z / target - 1) <= TOL
            fail += k > 0 and not ok        # the bare track is for comparison only: the board has solder mask
            say(f"{'INFO' if k == 0 else 'PASS' if ok else 'FAIL':9s} {name}, {geo}, {label}: {z:.1f} ohm, {100 * (z / target - 1):+.1f} %"
                + ("" if k == 0 else f" (limit +/-{100 * TOL:.0f} %, source Espressif's target, the fabricator's tolerance)"))
    for name, target, w, gap in (("50 ohm single on In2.Cu", 50, critical.W50_IN, None), ("90 ohm pair on In2.Cu", 90, critical.W90_IN, critical.GAP_IN),
                                 ("100 ohm pair on In2.Cu", 100, critical.W100_IN, critical.GAP_IN)):
        z = solve_inner(w, gap)
        ok = abs(z / target - 1) <= TOL
        fail += not ok
        say(f"{'PASS' if ok else 'FAIL':9s} {name}, {w} mm" + (f", gap {gap} mm" if gap else "") + f", between two ground planes: {z:.1f} ohm, "
            f"{100 * (z / target - 1):+.1f} % (limit +/-{100 * TOL:.0f} %, source Espressif's target, the fabricator's tolerance)")
    say()
    say(f"Summary: {fail} FAIL. Not covered: vias, bends, pads, connectors, loss, copper and laminate tolerance, the real solder mask.")
    if args.report:
        pathlib.Path(args.report).write_text("\n".join(out) + "\n")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
