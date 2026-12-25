#!/usr/bin/env python3
"""How far the board bends under the user key's switch and under a push on the rear socket, as
when the Core is put on the Dock's 24 pins.

  python3 tools/board_bend.py

A Kirchhoff plate of bare FR4, free edges, each screw head clamping a 3.8 mm disc of the board (w = 0 at its centre
and on its rim), solved by Rayleigh-Ritz on Legendre products. Checked against the beam formula for a narrow strip
within 2 %. Parts and the module's shield stiffen the real board. The key's load is put at the switch, the push is
spread over the 24 pins. The socket's data sheet gives no insertion force: the result is per 10 N, measure the force.
"""
import math
import pathlib
import sys

import numpy as np
from numpy.polynomial import legendre as leg

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mech as m  # noqa: E402

FORCE = 3.0                                       # N, C&K KMR231G (ck_kmr2.pdf)
SPEAKER = (21.1, 71.2)                            # LS701's corner nearest the socket (14.6, 64.7; 13 x 13 mm, 4 mm high)
PUSH = 10.0                                       # N, on the whole socket


def influence(holes, pts, E=18000.0, nu=0.15, N=18):
    """Matrix W (mm/N): W[i, j] is the bending at point i of pts (k x 2, PCB frame) under 1 N at point j."""
    a, b = m.PCB_W / 2, m.PCB_H / 2
    D = E * m.PCB_T ** 3 / (12 * (1 - nu ** 2))
    idx = [(i, j) for i in range(N) for j in range(N) if i + j < N + 2]
    g, wq = leg.leggauss(40)
    V = leg.legvander(g, N - 1).T                                         # (N, q)
    d1 = np.array([leg.legval(g, leg.legder(np.eye(N)[i])) for i in range(N)])
    d2 = np.array([leg.legval(g, leg.legder(np.eye(N)[i], 2)) for i in range(N)])

    def gram(A, B):
        return (A * wq) @ B.T

    G = {k: gram(*v) for k, v in {"VV": (V, V), "22": (d2, d2), "2V": (d2, V), "11": (d1, d1)}.items()}
    sx, sy = 1 / a, 1 / b
    ii = np.array([p[0] for p in idx]); jj = np.array([p[1] for p in idx])
    K = (G["22"][np.ix_(ii, ii)] * G["VV"][np.ix_(jj, jj)] * sx ** 4
         + G["VV"][np.ix_(ii, ii)] * G["22"][np.ix_(jj, jj)] * sy ** 4
         + nu * (G["2V"][np.ix_(ii, ii)] * G["2V"][np.ix_(jj, jj)].T
                 + G["2V"][np.ix_(ii, ii)].T * G["2V"][np.ix_(jj, jj)]) * sx ** 2 * sy ** 2
         + 2 * (1 - nu) * G["11"][np.ix_(ii, ii)] * G["11"][np.ix_(jj, jj)] * sx ** 2 * sy ** 2) * D * a * b

    def phi(p):
        p = np.atleast_2d(p)
        X = leg.legvander((p[:, 0] - a) / a, N - 1); Y = leg.legvander((p[:, 1] - b) / b, N - 1)
        return X[:, ii] * Y[:, jj]                                        # (k, n)

    sup = [(x + r * math.cos(t), y + r * math.sin(t)) for x, y in holes
           for r, t in [(0, 0)] + [(1.9, 2 * math.pi * k / 8) for k in range(8)]]
    C = phi(np.array(sup))
    n, c = len(idx), len(sup)
    A = np.block([[K, C.T], [C, np.zeros((c, c))]])
    P = phi(pts)
    Z = np.linalg.pinv(A) @ np.vstack([P.T, np.zeros((c, len(P)))])
    return P @ Z[:n]


def plate(holes, pts, **kw):
    """Bending (mm) under FORCE at each point of pts, the load at that same point."""
    return FORCE * np.diag(influence(holes, pts, **kw))


if __name__ == "__main__":
    root = np.array([m.USER_KEY])
    for E in (18000.0, 25000.0):                  # FR4, the low and the high end
        print(f"key:  E {E / 1000:.0f} GPa: {plate(m.HOLES, root, E=E)[0]:.4f} mm under {FORCE:.0f} N at ({root[0][0]:.2f}, {root[0][1]:.2f})")
    pts = np.array(m.TARGETS)
    # The USB-C shell stands in its hole in the body's bottom wall with 0.15 mm of play (USB_PLAY in tools/enclosure.py).
    # After that it holds the board too: here two of the discs above, near the shell's ends.
    n, play = len(pts), 0.15
    spots = np.array([*m.TARGETS, (m.USB_X, m.USB_MOUTH - 3), SPEAKER])
    for E in (18000.0, 25000.0):
        free, held = (influence(m.HOLES + more, spots, E=E)[:, :n].sum(axis=1) * PUSH / n
                      for more in ([], [(m.USB_X - 3.5, 70.9), (m.USB_X + 3.5, 70.9)]))
        first = play / free[n]                    # x PUSH: the shell touches
        print(f"socket: E {E / 1000:.0f} GPa, every {PUSH:.0f} N on {n} pins: {max(free[:n]):.3f} mm at the socket and {free[-1]:.3f} mm at "
              f"the speaker's corner, until the USB-C shell touches the body at {first * PUSH:.0f} N; from there {max(held[:n]):.3f} and "
              f"{abs(held[-1]):.3f} mm. Under 50 N the corner moves {first * free[-1] + (50 / PUSH - first) * abs(held[-1]):.2f} mm (0.37 mm are free)")
