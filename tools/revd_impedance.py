"""Quasi-static estimate for straight Rev D cross sections, dimensions in mm.

Run with numpy and scipy. The odd-mode symmetry plane is grounded. For a
single line the centre plane is insulating. Solve the electrostatic problem
twice to extract C (stack) and C0 (air), then Z = 1 / (c sqrt(C C0)).
No plating profile, fibre weave, dispersion, nearby vias, terminations,
forced ground fill or connector effects. Actual stack and coupon required.
"""
import math
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

C = 299792458
EPS0 = 8.8541878128e-12


def mesh(stops, step):
    blocks = []
    for a, b in zip(stops, stops[1:]):
        # Resolve conductor and interfaces exactly, coarsen the far field.
        pitch = step * (5 if a >= .52 else 1)
        blocks.append(np.linspace(a, b, int(math.ceil((b - a) / pitch)) + 1)[:-1])
    return np.r_[np.concatenate(blocks), stops[-1]]


def solve(width, gap, inner, step, dk_scale=1., dh_scale=1., etch=0.):
    # In2 between In3 (2116) and In1 (core). Outside, 3313 plus
    # assumed 0.010 mm mask on the conductor and 0.020 mm in the gap.
    h = (.1088 if inner else .0994) * dh_scale
    t = .0152 if inner else .035
    left = 0 if gap is None else (gap - etch) / 2
    right = left + (width + etch) * (.5 if gap is None else 1.)
    x = mesh(sorted({0., left, right, .52, 1.9}), step)
    y = mesh([0., h, h+t, h+t+.20*dh_scale] if inner else
             [0., h, h+.020, h+t, h+t+.010, .52, 1.9], step)
    X, Y = np.meshgrid(x, y)
    metal = (X >= left) & (X <= right) & (Y >= h) & (Y <= h+t)
    ground = (Y == 0) | ((X == 0) & (gap is not None)) | ((Y == y[-1]) & inner)
    free = (~(ground | metal)).ravel()
    xm, ym = np.meshgrid((x[1:]+x[:-1])/2, (y[1:]+y[:-1])/2)
    if inner:
        er = np.where(ym < h, 4.16, 4.6) * dk_scale
    else:
        coat = np.where((xm >= left) & (xm <= right), t+.010, .020)
        er = np.where(ym < h, 4.1*dk_scale, np.where(ym < h+coat, 3.5, 1.0))
    j = np.arange(X.size).reshape(X.shape)
    a = np.r_[j[:-1, :].ravel(), j[:, :-1].ravel()]
    b = np.r_[j[1:, :].ravel(), j[:, 1:].ravel()]
    ratio = np.diff(x)[None,:] / np.diff(y)[:,None]

    def capacitance(dielectric):
        # Each rectangular cell contributes half a face to each edge.
        v = np.pad(.5*ratio*dielectric, ((0,0),(1,1)))
        u = np.pad(.5*dielectric/ratio, ((1,1),(0,0)))
        g = np.r_[(v[:,1:]+v[:,:-1]).ravel(), (u[1:]+u[:-1]).ravel()]
        A = coo_matrix((np.r_[g,g,-g,-g], (np.r_[a,b,a,b],np.r_[a,b,b,a])),
                       shape=(X.size,X.size)).tocsr()
        voltage = metal.ravel().astype(float)
        voltage[free] = spsolve(A[free][:,free], -(A @ voltage)[free])
        return EPS0 * (g @ (voltage[a]-voltage[b])**2)
    c0, c = capacitance(1.), capacitance(er)
    return (2. if gap is not None else .5) / (C * math.sqrt(c0*c))


SECTIONS = [
    ("Core USB", .1356, .1502, False),
    ("Core SDIO outside", .1509, None, False),
    ("Core SDIO In2", .108, None, True),
    ("Core DSI and MDI In2", .100, .208, True),
    ("Core RMII outside", .152, None, False),
    ("Reference only, removed RMII neck", .100, None, False),
    ("Dock MDI outside", .136, .164, False),
]

if __name__ == '__main__':
    print('Section | mesh 5um | mesh 2.5um | stress low Z | stress high Z')
    for sample, w, gap, inside in SECTIONS:
        cases = [(.005,), (.0025,), (.005, 1.05, .90, .010), (.005, .95, 1.10, -.010)]
        print(sample, *(round(solve(w, gap, inside, *c), 2) for c in cases), sep=' | ', flush=True)
