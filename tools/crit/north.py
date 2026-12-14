"""Group north: SDIO P4 (U1) to the C5 module (U2), and the 40 MHz crystal Y1.

SDIO runs on SDMMC slot 1 over the GPIO matrix (since 2026-12-02): GPIO39-44 carry the six lines in the module's pad
order (hardware/inputs/maratus-core-gpio-map.csv), so all six run pin to pin without crossing: north from the P4,
west north of the crystal, and down a staircase into the module's pads 14 to 9.

Since 2026-12-13 (six layers) the middle of that way lies on the inner signal layer, between two ground planes
(Espressif's P4 guidelines for boards of more than four layers): the lines go down north of R302, where they stand
0.42 to 0.85 mm apart, in two rows of vias with the clock's two guard vias among them (ROW_A, ROW_B), and the five
data lines come up again in two rows at the west end of the run west (RISE), 5 to 7 mm before their
series parts; from there the staircase is on F.Cu as before. The clock stays inside down to its last row and
comes up 3 mm before the module's pad (X_CLK).

Ground copper round the clock (Espressif: "surround the SDIO_CLK trace with ground copper"; since 2026-12-02): a
0.14 mm GND track on each side of CLK, 0.1 mm from it, on the clock's layer, the neighbours 0.5 mm from CLK. Where
the neighbours stand 0.85 mm from CLK there is room for GND vias on the guards: in both via patterns, at a bulge
of the run west and along the clock's last row at the module, so that no guard runs more than about 10 mm without a
via (a tenth of a wavelength or less up to about 1.5 GHz). The other data lines are 0.42 mm apart.
R302 (CLK) stands north of the P4, at the source; the other five series parts stand in the module's rows at 1.27 mm.
The pull-ups and the clock capacitor stand between the lines at the module.
"""
import pathlib
import sys

import route  # noqa: E402
from critical import GVIA, INNER, VIA, W50, W50_IN  # noqa: E402
from route import walk  # noqa: E402

V33 = (0.4, 0.2)
WS = 0.2            # 3V3 and GND stubs
GW = 0.14           # the clock's guard tracks: 0.105 mm to CLK and its neighbours at 0.25 mm (SDIO class: 0.1 mm)

# ---- SDIO
ORDER = ('D2', 'D3', 'CMD', 'CLK', 'D0', 'D1')
P4PIN = {'D2': 80, 'D3': 81, 'CMD': 82, 'CLK': 83, 'D0': 84, 'D1': 86}     # GPIO39..44; pad 85 is VDD_IO_5 (3V3)
C5PIN = {'D2': 14, 'D3': 13, 'CMD': 12, 'CLK': 11, 'D0': 10, 'D1': 9}
SER = {'D2': 'R306', 'D3': 'R307', 'CMD': 'R303', 'CLK': 'R302', 'D0': 'R304', 'D1': 'R305'}
# offset from CLK, positive to the west in the vertical and to the south in the run (left of travel): where guard
# vias stand (lower vertical, bulges) and elsewhere
S_WIDE = {'D2': -1.69, 'D3': -1.27, 'CMD': -0.85, 'CLK': 0.0, 'D0': 0.85, 'D1': 1.27}
S = {'D2': -1.34, 'D3': -0.92, 'CMD': -0.5, 'CLK': 0.0, 'D0': 0.5, 'D1': 0.92}
G, G_WIDE = 0.25, 0.425   # guard offsets
XC = 47.73          # CLK north of the fan-out
YC = 5.75           # CLK in the run west (D2 at 4.41 clears U10's pin 2 on the way down)
XDC = 32.84         # CLK on the way down (D1 at 33.76 clears TP303)
YT = 9.3            # the lines close in from S_WIDE to S between YT and YT - 0.35
BULGES = (43.0,)    # x of the run's bulge with guard vias (a second one at 37.5 until 2026-12-13: the guards' vias
                    # at X_G stand 2.6 mm west of it now)
C1, C2, C3 = 0.5, 0.3, 0.3  # 45-degree chamfers: corner north of the P4, into the way down, out of it
R302_Y = 11.6       # CLK's series part, upright (pad 1 south, to the P4)
R_X = {'D2': 30.62, 'D3': 30.62, 'CMD': 30.62, 'D0': 32.4, 'D1': 32.4}    # the others in the module's rows (pad 1 east)
GUARD_VIA_LOW = 13.15            # y of the ground vias beside CLK below R302
# down to the inner layer north of R302: D1, D3 and the guards' vias in row A, the others in row B (y). The rows are
# 1.0 mm apart: at 0.6 mm the antipads of CMD's, D2's and D3's vias ran together in the ground planes and D3 had
# 0.57 mm without reference copper (check_layout G5, limit 0.5 mm).
ROW_A, ROW_B = 10.5, 9.5
ROW_G = ROW_A - 0.15            # the guards' vias: within 1.0 mm of row B's vias too (check_layout G4)
DIVE = {'D1': ROW_A, 'D3': ROW_A, 'D0': ROW_B, 'CLK': ROW_B, 'CMD': ROW_B, 'D2': ROW_B}
G_D2 = ((50.0, 10.15), (35.7, 3.4))     # D2 is the outermost line: a ground via of its own beside each of its vias
# up again on the run west: the lines spread to S_WIDE between XW + 0.35 and XW, come up at RISE, the guards' vias
# stand at X_G, and on F.Cu the lines close in again between XN and XN - 0.35.
#   - north of the clock (XW[False]): D2 and CMD at 35.7, D3 1.0 mm on at 34.7, because D3 passes between their vias;
#   - south of it (XW[True]): the lines spread only west of PWR_SRC_ST's via at (36.0, 7.4), whose antipad D1 would
#     cross at the wide pitch; D0 at 35.2, D1 at 34.7 (it passes D0's via on one side only).
XW, XN = {False: 36.25, True: 35.4}, 34.45
X_G = 34.85
RISE = {'D2': 35.7, 'CMD': 35.7, 'D3': 34.7, 'D0': 35.2, 'D1': 34.7}
X_CLK = 29.0                     # the clock comes up in its last row, between the guard vias of both rows
Y_NG, Y_SG = 8.575, 9.845        # the guard vias' rows at the module, midway between CMD, CLK and D0
STRIP_OFF, STRIP_W = 0.43, 0.45  # the guard strip along the clock's last row: centre from CLK, width
X_NG_VIAS, X_SG_VIAS = (31.9, 29.3, 26.7), (32.0, 29.6, 28.75)   # 28.75: C304's own GND via
# fan-out from the pads (0.35 mm pitch): extra points, then (x, y) where the 45-degree jog to the lower vertical starts
# (the outer lines turn first, so that an inner one never heads for the corner of the next)
FAN = {'D1': ([], (46.925, 15.6)), 'D0': ([(47.65, 16.275)], (47.65, 14.3)), 'CLK': ([], (47.975, 13.9)),
       'CMD': ([], (48.325, 13.9)), 'D3': ([], (48.675, 14.1)), 'D2': ([], (49.025, 14.3))}

# ---- crystal
Y1 = (42.2, 9.98, -90)
PLACE = {
    'Y1': Y1,
    'R204': (41.6, 14.0, 90), 'R205': (42.75, 14.0, 90),
    'C236': (39.3, 8.88, 180), 'C237': (44.6, 12.75, 0),
    # pull-ups and the clock capacitor between the lines at the module
    'R311': (27.6, 4.765, 0), 'R312': (28.7, 6.035, 0), 'R308': (27.6, 7.305, 0),
    'C304': (27.6, 9.845, 0), 'R309': (27.6, 11.115, 0), 'R310': (27.6, 12.385, 0),
}
PLACE[SER['CLK']] = (XC, R302_Y, 90)
PLACE.update({SER[n]: (R_X[n], {'D2': 5.40, 'D3': 6.67, 'CMD': 7.94, 'D0': 10.48, 'D1': 11.75}[n], 180) for n in R_X})

ZONES = []
# B.Cu kept free under the crystal, its capacitors and its traces (round the GND via at 41.35, 12.35)
NO_B = [(38.5, 7.7, 44.1, 12.1), (39.9, 12.2, 41.05, 15.45), (41.65, 12.2, 43.3, 15.45), (41.05, 12.65, 41.65, 15.45)]
NO_F = NO_B        # round the crystal no foreign track on F.Cu either: a keep-out for the placer and the router only


def draw(pad):
    """The plan and {net: pin-to-pin track length of the main path}."""
    p = route.Plan()
    run = {}

    def t(net, pts, w=W50, lay='F.Cu', main=True):
        n = p.track(net, lay, w, pts)
        if main:
            run[net] = run.get(net, 0.0) + n

    # ---- SDIO
    def run_west(y, b):
        """The run west at y with the bulges, which move the line by b at 45 degrees."""
        pts = []
        for xb in BULGES:
            pts += [(xb + 0.45 + abs(b), y), (xb + 0.45, y + b), (xb - 0.45, y + b), (xb - 0.45 - abs(b), y)] if b else []
        return pts

    for n in ORDER:
        x0, y0 = pad('U1', P4PIN[n])
        extra, (xs, ys) = FAN[n]
        xl, xu = XC - S_WIDE[n], XC - S[n]
        yr, yw = YC + S[n], YC + S_WIDE[n]
        xd = XDC + S[n]
        py = pad('U2', C5PIN[n])[1]
        fan = walk([(x0, y0), (x0, 16.3)] + extra + [(xs, ys), (xl, ys - abs(xl - xs))])
        dive = (xl, DIVE[n])
        up = [dive, (xl, YT), (xu, YT - abs(xu - xl)), (xu, yr + C1), (xu - C1, yr)]
        west = run_west(yr, 0.35 * (S[n] > 0) - 0.35 * (S[n] < 0))
        down = [(xd + C2, yr), (xd, yr + C2), (xd, py - C3), (xd - C3, py)]
        if n == 'CLK':
            r1, r2 = pad('R302', 1), pad('R302', 2)
            net, rise = '/wifi/SDIO_CLK_C5', (X_CLK, py)
            t('/SDIO_CLK', fan + [r1])
            t(net, [r2, dive])
            t(net, up + west + down + [rise], W50_IN, INNER)
            t(net, [rise, pad('U2', C5PIN[n])])
        else:
            r1, r2 = pad(SER[n], 1), pad(SER[n], 2)
            net, rise, b = '/SDIO_' + n, (RISE[n], yw), abs(yw - yr)
            t(net, fan + [dive])
            xw = XW[S[n] > 0]
            t(net, up + west + [(xw + b, yr), (xw, yw), rise], W50_IN, INNER)
            t(net, [rise, (XN, yw), (XN - b, yr)] + down + [r1])
            t('/wifi/SDIO_%s_C5' % n, [r2, pad('U2', C5PIN[n])])
        p.via(net, *dive, *VIA)
        p.via(net, *rise, *VIA)
    for x, y in G_D2:
        p.via('GND', x, y, *GVIA)

    # ---- the clock's guards, on its layer: sigma -1 on the CMD side (east, then north), +1 on the D0 side (west, then
    # south). Inner layer from the vias at row A to the clock's via in its last row.
    for sigma in (-1, 1):
        xl, xu = XC - sigma * G_WIDE, XC - sigma * G
        yg, yw, d = YC + sigma * G, YC + sigma * G_WIDE, G_WIDE - G
        xd = XDC + sigma * G
        for y in (GUARD_VIA_LOW, ROW_G):
            p.via('GND', xl, y, *GVIA)
        pts = [(xl, ROW_G), (xl, YT), (xu, YT - d), (xu, yg + C1), (xu - C1, yg)]
        pts += run_west(yg, sigma * d)
        for xb in (*BULGES, X_G):
            p.via('GND', xb, yw, *GVIA)
        xw = XW[sigma > 0]
        pts += [(xw + d, yg), (xw, yw), (XN, yw), (XN - d, yg)]
        # along the clock's last row the guard is a 0.45 mm strip 0.13 mm from CLK, its vias midway to the next row;
        # west of the clock's via the northern one goes on on F.Cu (south of the clock stands C304's ground pad)
        yvia, vias = (Y_NG, X_NG_VIAS) if sigma < 0 else (Y_SG, X_SG_VIAS)
        ystrip = pad('U2', C5PIN['CLK'])[1] + sigma * STRIP_OFF
        pts += [(xd + C2, yg), (xd, yg + C2), (xd, ystrip - 0.2), (xd - 0.2, ystrip)]
        t('GND', pts, GW, INNER, main=False)
        t('GND', [(xd - 0.35, ystrip), (X_CLK + 0.45, ystrip)], STRIP_W, INNER, main=False)
        if sigma < 0:
            t('GND', [(vias[1], yvia), (X_CLK - 0.245, yvia), (X_CLK - 0.45, ystrip)], GW, main=False)
            t('GND', [(X_CLK - 0.45, ystrip), (vias[-1], ystrip)], STRIP_W, main=False)
        for x in vias:
            if x != 28.75:
                p.via('GND', x, yvia, *GVIA)

    # ---- pull-ups (pad 1 3V3, pad 2 the line) and the clock capacitor
    for ref, net, line_y in (('R311', '/wifi/SDIO_D2_C5', 5.40), ('R312', '/wifi/SDIO_D3_C5', 6.67),
                             ('R308', '/wifi/SDIO_CMD_C5', 7.94), ('R309', '/wifi/SDIO_D0_C5', 10.48),
                             ('R310', '/wifi/SDIO_D1_C5', 11.75)):
        x2, y2 = pad(ref, 2)
        t(net, [(x2, y2), (x2, line_y)], main=False)
        x1, y1 = pad(ref, 1)
        xv3 = 27.6 if ref == 'R312' else 26.45
        t('3V3', [(x1, y1), (xv3, y1)], WS, main=False)
        p.via('3V3', xv3, y1, *V33)
    x1, y1 = pad('C304', 1)
    t('/wifi/SDIO_CLK_C5', [(x1, y1), (x1, 9.21)], main=False)
    x2, y2 = pad('C304', 2)
    t('GND', [(x2, y2), (28.75, y2)], WS, main=False)
    p.via('GND', 28.75, y2, *GVIA)

    # ---- 3V3 pin 85 between D1 and D0
    t('3V3', [pad('U1', 85), (47.275, 16.3), (47.25, 16.275), (47.25, 14.7)], WS, main=False)   # via between TX_EN and REF_CLK of the Ethernet band on B.Cu
    p.via('3V3', 47.25, 14.7, *V33)

    # ---- crystal
    t('/p4-core/XTAL_P', walk([pad('U1', 100), (42.025, 15.4), (41.6, 14.975), pad('R204', 1)]))
    t('/p4-core/XTAL_N', walk([pad('U1', 99), (42.375, 15.4), (42.75, 15.025), pad('R205', 1)]))
    xp, yp = pad('Y1', 1)
    t('/p4-core/XTAL_P_X', walk([pad('R204', 2), (40.3, 12.19), (40.3, yp), (xp, yp)]))
    t('/p4-core/XTAL_P_X', [(40.3, yp), pad('C236', 1)], main=False)
    xn, yn = pad('Y1', 3)
    t('/p4-core/XTAL_N_X', walk([pad('R205', 2), (42.75, 12.08), (xn, yn)]))
    t('/p4-core/XTAL_N_X', [(42.75, 12.75), pad('C237', 1)], main=False)
    # 3V3 pins 101, 102: one via north-west, away from XTAL_P
    t('3V3', [pad('U1', 101), (41.675, 16.3), (41.45, 15.75)], WS, main=False)
    t('3V3', [pad('U1', 102), (41.325, 16.3), (41.45, 15.75)], WS, main=False)
    p.via('3V3', 41.45, 15.75, *V33)
    # ground: crystal GND pads, load capacitors
    for (x, y), (vx, vy) in ((pad('Y1', 2), (41.35, 12.35)), (pad('Y1', 4), (44.45, 8.0)),
                             (pad('C236', 2), (38.2, 8.88)), (pad('C237', 2), (45.08, 13.5))):
        t('GND', [(x, y), (vx, vy)], WS, main=False)
        p.via('GND', vx, vy, *GVIA)
    return p, run


def whole(run, n):
    return run['/SDIO_' + n] + run['/wifi/SDIO_' + n + '_C5']


def build(pad):
    plan, run = draw(pad)
    w = {n: whole(run, n) for n in ORDER}
    print('north: whole runs (mm)', {n: round(w[n], 3) for n in ORDER},
          'against CLK (mil)', {n: round((w[n] - w['CLK']) / 0.0254) for n in ORDER})
    return plan
