"""Group north: SDIO P4 (U1) to the C5 module (U2), and the 40 MHz crystal Y1.

SDIO runs on SDMMC slot 1 over the GPIO matrix (since 2026-12-02): GPIO39-44 carry the six lines in the module's pad
order (hardware/inputs/maratus-core-gpio-map.csv), so all six run on F.Cu pin to pin without a via and without
crossing: north from the P4, west north of the crystal, and down a staircase into the module's pads 14 to 9.
The six series parts stand upright in the lines just north of the P4, in two rows; the pull-ups and the clock
capacitor stand between the lines at the module.
"""
import pathlib
import sys

import route  # noqa: E402
from critical import W50, GVIA  # noqa: E402
from route import walk  # noqa: E402

V33 = (0.4, 0.2)
WS = 0.2            # 3V3 and GND stubs

# ---- SDIO. Line k = 0..5: east to west north of the P4, north to south in the run west, west to east on the way
# down at the module.
ORDER = ('D2', 'D3', 'CMD', 'CLK', 'D0', 'D1')
P4PIN = {'D2': 80, 'D3': 81, 'CMD': 82, 'CLK': 83, 'D0': 84, 'D1': 86}     # GPIO39..44; pad 85 is VDD_IO_5 (3V3)
C5PIN = {'D2': 14, 'D3': 13, 'CMD': 12, 'CLK': 11, 'D0': 10, 'D1': 9}
SER = {'D2': 'R306', 'D3': 'R307', 'CMD': 'R303', 'CLK': 'R302', 'D0': 'R304', 'D1': 'R305'}
PITCH = 0.5
XV = 49.35          # x of line 0 north of the fan-out (0.175 mm clear of EN_DCDC at x 49.65)
YR = 4.35           # y of line 0 in the run west
XD = 31.05          # x of line 0 on the way down at the module (line 5 stays 0.5 mm clear of TP303, TP301)
YF = 14.0           # where the fan-out ends; the 3V3 via of pad 85 sits in it at (47.25, 14.7)
C1, C2 = 0.5, 0.3   # 45-degree chamfers: the corner north of the P4, the two corners of the way down
# series parts upright in the lines north of the P4 (pad 1 south, to the P4): D1, CLK, D3 in row A, D0, CMD in row B,
# so that no two stand side by side at the 0.5 mm pitch. Beside D2 there is no room (EN_DCDC at x 49.65 up to y 10.6,
# then the courtyards of U4 and C202): its part stands in its own row west of the corner, the northmost line.
ROW_A, ROW_B = 12.9, 9.6
xv = {n: XV - k * PITCH for k, n in enumerate(ORDER)}
yr = {n: YR + k * PITCH for k, n in enumerate(ORDER)}
xd = {n: XD + k * PITCH for k, n in enumerate(ORDER)}
R_D2 = (47.8, YR, 180)          # pad 1 east, to the P4
# fan-out from the pads (0.35 mm pitch) to the lines: (y where the 45-degree jog starts, extra points before it)
FAN = {'D1': (16.3, []), 'D0': (14.3, [(47.65, 16.275)]), 'CLK': (14.125, []), 'CMD': (14.025, []),
       'D3': (14.175, []), 'D2': (14.325, [])}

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
PLACE.update({SER[n]: (xv[n], ROW_A if n in ('D1', 'CLK', 'D3') else ROW_B, 90) for n in ORDER if n != 'D2'})
PLACE[SER['D2']] = R_D2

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
    for n in ORDER:
        x0, y0 = pad('U1', P4PIN[n])
        start, extra = FAN[n]
        x = 47.65 if n == 'D0' else x0          # D0 keeps clear of the 3V3 via down to y 14.3, then moves west
        fan = walk([(x0, y0), (x0, 16.3)] + extra + [(x, start), (xv[n], start - abs(xv[n] - x))])
        corner = [(xv[n], yr[n] + C1), (xv[n] - C1, yr[n])]
        py = pad('U2', C5PIN[n])[1]
        down = [(xd[n] + C2, yr[n]), (xd[n], yr[n] + C2), (xd[n], py - C2), (xd[n] - C2, py), pad('U2', C5PIN[n])]
        r1, r2 = pad(SER[n], 1), pad(SER[n], 2)
        if n == 'D2':
            t('/SDIO_D2', fan + corner + [r1])
            t('/wifi/SDIO_D2_C5', [r2] + down)
        else:
            t('/SDIO_' + n, fan + [r1])
            t('/wifi/SDIO_%s_C5' % n, [r2] + corner + down)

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
