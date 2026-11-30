"""Group north: SDIO P4 (U1) to the C5 module (U2), and the 40 MHz crystal Y1.

CLK, CMD, D2, D3 run on F.Cu pin to pin. D0 and D1 dive to B.Cu right next to the P4 (their pin order cannot be
joined on one layer), run under the F.Cu lines over a GND strip on In2 and come up next to the module.
"""
import pathlib
import sys

import route  # noqa: E402
from critical import W50, VIA, GVIA  # noqa: E402
from route import walk, offset, meander  # noqa: E402

V33 = (0.4, 0.2)
WS = 0.2            # 3V3 and GND stubs

# ---- crystal
Y1 = (42.2, 9.98, -90)
PLACE = {
    'Y1': Y1,
    'R204': (41.6, 14.0, 90), 'R205': (42.75, 14.0, 90),
    'C236': (39.3, 8.88, 180), 'C237': (44.6, 12.75, 0),
    # SDIO series parts near the P4: row A (CLK, D2), row B (D3)
    'R302': (47.65, 10.85, 90), 'R306': (48.89, 10.85, 90), 'R307': (48.27, 8.8, 90),
    # CMD's series part next to the module: the clock passes between its pads
    'R303': (31.0, 7.94, 180),
    # D0, D1 series parts next to the module (no room at the P4 beside their vias)
    'R304': (30.5, 10.48, 180), 'R305': (30.6, 11.75, 180),
    # pull-ups and the clock capacitor between the lines at the module
    'R311': (27.6, 4.765, 0), 'R312': (28.7, 6.035, 0), 'R308': (27.6, 7.305, 0),
    'C304': (27.6, 9.845, 0), 'R309': (27.6, 11.115, 0), 'R310': (27.6, 12.385, 0),
}

XM = 32.5           # D0/D1 B.Cu run: x of the descent at the module
YB = 4.8            # y of the B.Cu run westwards (centre of the two lines)
BP = 0.45           # pitch of the B.Cu pair of lines

# three separate pieces (touching zones of one net would need distinct priorities), each with its own GND vias
ZONES = [
    ('In2.Cu', 'GND', (47.6, 3.6, 49.75, 13.7)),
    ('In2.Cu', 'GND', (33.47, 3.6, 47.58, 5.7)),
    ('In2.Cu', 'GND', (31.6, 3.6, 33.45, 12.45)),
]
# B.Cu kept free under the crystal, its capacitors and its traces (round the GND via at 41.35, 12.35)
NO_B = [(38.5, 7.7, 44.1, 12.1), (39.9, 12.2, 41.05, 15.45), (41.65, 12.2, 43.3, 15.45), (41.05, 12.65, 41.65, 15.45)]
NO_F = NO_B        # round the crystal no foreign track on F.Cu either: a keep-out for the placer and the router only
YC = 6.075          # centre of the four F.Cu lines westwards (CMD 6.75, CLK 6.30, D3 5.85, D2 5.40)


def draw(pad, eu, ecmd, e3):
    """The plan with the F.Cu bundle made longer by eu (two Us northwards, the same for its four lines) and CMD by
    ecmd more (one U southwards). Returns (plan, {net: pin-to-pin track length of the main path})."""
    p = route.Plan()
    run = {}

    def t(net, pts, w=W50, lay='F.Cu', main=True):
        n = p.track(net, lay, w, pts)
        if main:
            run[net] = run.get(net, 0.0) + n

    # ---- SDIO, F.Cu lines: north from the P4, the bundle westwards, into the module's pads
    a, b = (46.45, YC), (36.35, YC)
    amp = eu / 4 + 0.5 * (2 - 2 ** 0.5) * 2 + 0.01      # two Us (see route.meander)
    centre = [a] + (meander(a, b, eu, -1, amp=amp, c=0.5, flat=1.4, gap=2.2)[1:-1] if eu > 1e-6 else []) + [b]
    line = lambda s: offset(centre, s)                   # s > 0: south of the centre line
    cmd = line(0.675)
    cmd_m = meander((36.15, 6.75), (33.9, 6.75), ecmd, 1, amp=2.0, c=0.3, flat=0.4) if ecmd > 1e-6 else []
    t('/SDIO_CMD', walk([pad('U1', 86), (46.925, 16.3), (46.85, 16.225), (46.85, 7.05), (46.55, 6.75)]) + cmd
      + cmd_m + walk([(32.11, 6.75), (31.51, 7.35), pad('R303', 1)]))
    t('/wifi/SDIO_CMD_C5', [pad('R303', 2), pad('U2', 12)])
    t('/SDIO_CLK', walk([pad('U1', 84), (47.625, 16.3), (47.65, 16.275), pad('R302', 1)]))
    t('/wifi/SDIO_CLK_C5', walk([pad('R302', 2), (47.65, 6.9), (47.05, 6.30)]) + line(0.225)
      + walk([(31.3, 6.30), (31.0, 6.6), (31.0, 8.91), (30.7, 9.21), pad('U2', 11)]))
    t('/SDIO_D3', walk([pad('U1', 83), (47.975, 12.165), (48.27, 11.87), pad('R307', 1)]))
    t('/wifi/SDIO_D3_C5', walk([pad('R307', 2), (48.27, 6.91), (47.21, 5.85)]) + line(-0.225)
      + walk([(30.6, 5.85), (29.78, 6.67), (27.35, 6.67)])
      + (meander((27.35, 6.67), (25.95, 6.67), e3, -1, amp=1.0, c=0.2, flat=0.4) if e3 > 1e-6 else []) + [pad('U2', 13)])
    t('/SDIO_D2', walk([pad('U1', 82), (48.325, 12.45), (48.89, 11.885), pad('R306', 1)]))
    t('/wifi/SDIO_D2_C5', walk([pad('R306', 2), (48.89, 6.93), (47.36, 5.40)]) + line(-0.675) + [pad('U2', 14)])

    # ---- D0, D1: F.Cu to vias at the P4, B.Cu run, vias at the module
    v1, v0 = (48.8, 13.3), (49.25, 12.3)
    t('/SDIO_D1', walk([pad('U1', 81), (48.675, 13.425), v1]))
    t('/SDIO_D0', walk([pad('U1', 80), (49.025, 13.9), (49.25, 13.675), v0]))
    c, xc = 0.6, 48.5
    bc = [(xc, 11.6), (xc, YB + c), (xc - c, YB), (XM + c, YB), (XM, YB + c), (XM, 10.48)]
    t('/SDIO_D1', [v1, (48.275, 12.775)] + offset(bc, BP / 2) + [(XM + BP / 2, 11.75)], lay='B.Cu')
    t('/SDIO_D0', [v0, (48.725, 11.775)] + offset(bc, -BP / 2), lay='B.Cu')
    u1, u0 = (XM + BP / 2, 11.75), (XM - BP / 2, 10.48)
    for net, at in (('/SDIO_D1', v1), ('/SDIO_D0', v0), ('/SDIO_D1', u1), ('/SDIO_D0', u0)):
        p.via(net, *at, *VIA)
    t('/SDIO_D0', [u0, pad('R304', 1)])
    t('/wifi/SDIO_D0_C5', [pad('R304', 2), pad('U2', 10)])
    t('/SDIO_D1', [u1, pad('R305', 1)])
    t('/wifi/SDIO_D1_C5', [pad('R305', 2), pad('U2', 9)])
    # ground return vias at both ends, inside the In2 GND strip pieces
    for x, y in ((48.75, 12.6), (49.4, 4.15), (47.2, 4.15), (34.5, 4.15), (31.9, 11.2), (33.25, 11.1)):
        p.via('GND', x, y, *GVIA)

    # ---- pull-ups (pad 1 3V3, pad 2 the line) and the clock capacitor
    for ref, net, line_y in (('R311', '/wifi/SDIO_D2_C5', 5.40), ('R312', '/wifi/SDIO_D3_C5', 6.67),
                             ('R308', '/wifi/SDIO_CMD_C5', 7.94), ('R309', '/wifi/SDIO_D0_C5', 10.48),
                             ('R310', '/wifi/SDIO_D1_C5', 11.75)):
        x2, y2 = pad(ref, 2)
        t(net, [(x2, y2), (x2, line_y)], main=False)
        x1, y1 = pad(ref, 1)
        xv = 27.6 if ref == 'R312' else 26.45
        t('3V3', [(x1, y1), (xv, y1)], WS, main=False)
        p.via('3V3', xv, y1, *V33)
    x1, y1 = pad('C304', 1)
    t('/wifi/SDIO_CLK_C5', [(x1, y1), (x1, 9.21)], main=False)
    x2, y2 = pad('C304', 2)
    t('GND', [(x2, y2), (28.75, y2)], WS, main=False)
    p.via('GND', 28.75, y2, *GVIA)

    # ---- 3V3 pin 85 between CMD and CLK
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


SDIO = ('CLK', 'CMD', 'D0', 'D1', 'D2', 'D3')


def whole(run, n):
    return run['/SDIO_' + n] + run['/wifi/SDIO_' + n + '_C5']


def build(pad):
    _, run = draw(pad, 0.0, 0.0, 0.0)
    w = {n: whole(run, n) for n in SDIO}
    eu = (w['D0'] + w['D1']) / 2 - w['CLK']             # the B.Cu lines are the longest: the clock is made as long
    ecmd = w['CLK'] - w['CMD']
    e3 = w['CLK'] - w['D3'] - 0.3                        # D3's U at the module is small: 0.3 mm short is kept
    plan, run = draw(pad, eu, ecmd, e3)
    print('north: whole runs (mm)', {n: round(whole(run, n), 3) for n in SDIO}, f'eu {eu:.3f} ecmd {ecmd:.3f} e3 {e3:.3f}')
    return plan
