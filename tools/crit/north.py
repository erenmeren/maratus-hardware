"""Group north: SDIO from the ring's In2 exits to the C5 module U2, the C5's control
lines, straps and test pads, and the supervisor U10 with SUP_RESET_N and P4_EN.

SDIO (Espressif ESP32-P4 hardware design guidelines, SDIO section, p.23-28 of
docs/reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf): 50 ohm, data and CMD within 50 mil of the
clock, ground copper round the clock, on an inner layer through vias with a pair of ground vias at each change of
layer. The six lines run on In2.Cu (between the GND planes In1 and In3) from the ring's exits north through the
channel x 42.95..46.85, west in the band north of the crystal, down in x 33.0..36.3 and west into a column of vias
at x 33.25, one row per module pad (y of U2's pads 14..9). In the column a GND via stands midway between each two
signal vias: two ground vias per signal via. From each via a short F.Cu stub goes into pad 1 of the series part
(R302..R307, all at x 32.1, rot 180) and from pad 2 a straight F.Cu line goes west into the module's pad.
The clock has a GND guard track (GW) on each side on In2, 0.25 mm from it (0.30 mm in its last row), with ground
vias at the channel's north end, at two bulges of the band (x 42.6 and 38.3, the other lines step 0.27 mm away from
the clock there) and in the column; on F.Cu two GND strips run beside the clock between R302 and the module.
"""
import route
from critical import GVIA, VIA, W50, W50_IN

W = 0.1             # slow lines
WS = 0.2            # 3V3 and GND stubs
V33 = (0.4, 0.2)    # 3V3 via
GW = 0.14           # the clock's guard tracks on In2

# ---- SDIO
ORDER = ('D2', 'D3', 'CMD', 'CLK', 'D0', 'D1')
SER = {'D2': 'R306', 'D3': 'R307', 'CMD': 'R303', 'CLK': 'R302', 'D0': 'R304', 'D1': 'R305'}
C5PAD = {'D2': 14, 'D3': 13, 'CMD': 12, 'CLK': 11, 'D0': 10, 'D1': 9}
ROW = {'D2': 5.40, 'D3': 6.67, 'CMD': 7.94, 'CLK': 9.21, 'D0': 10.48, 'D1': 11.75}    # U2's pads 14..9
# the ring's ends on In2 (docs/research/exits.txt); D2 starts at the ring's via (46.70, 12.75)
EXIT = {'D1': (44.06, 12.9), 'D0': (44.34, 12.9), 'CLK': (45.10, 12.9), 'CMD': (45.53, 12.9),
        'D3': (46.30, 13.2), 'D2': (46.70, 12.75)}
# first steps after the exit: CMD 0.07 east (room for the clock's east guard), D2 0.05 west (clear of the ring's
# EN_DCDC via at (47.05, 12.0)), D3 0.40 west (room for a GND via beside the ring's D2 via, at about (46.28, 12.3),
# which the lead may add: it lies inside contract N3)
JOG = {'CMD': [(45.60, 12.83)], 'D3': [(45.90, 12.8)], 'D2': [(46.65, 12.70)]}
XCH = {'D1': 44.06, 'D0': 44.34, 'CLK': 45.10, 'CMD': 45.60, 'D3': 45.90, 'D2': 46.65}   # channel, north
YB = {'D2': 3.65, 'D3': 4.07, 'CMD': 4.49, 'CLK': 4.99, 'D0': 5.49, 'D1': 5.91}       # band, west
XD = {'D2': 33.75, 'D3': 34.17, 'CMD': 34.59, 'CLK': 35.09, 'D0': 35.59, 'D1': 36.01}  # descent, south
XV = 33.25                                    # the via column
YG = (4.765, 6.035, 7.305, 8.575, 9.845, 11.115, 12.385)   # GND vias of the column
BULGES = (42.6, 38.3)                         # x of the bulges with a guard via on each side of the clock
BH, BF = 0.27, 0.45                           # bulge: step away from the clock, half length of its flat
# guards: (x in the channel, y in the band, x in the descent, y of the last row, column via)
GUARD_S = dict(start=(44.72, 14.44), x=44.72, y=5.24, xd=35.34, yr=9.51, end=(XV, 9.845), via=(44.72, 6.1))
GUARD_N = dict(start=(45.35, 12.6), x=45.35, y=4.74, xd=34.84, yr=8.91, end=(XV, 8.575), via=None)
GVY = {'S': YB['CLK'] + 0.38, 'N': YB['CLK'] - 0.38}       # guard vias at the bulges
# F.Cu GND strips beside CLK_C5 (between the CMD and CLK rows, and the CLK and D0 rows)
STRIP_W = 0.75
STRIP_N = ((26.6, 8.575), (30.6, 8.575))
STRIP_S = ((28.08, 9.845), (30.6, 9.845))     # from C304's GND pad
STRIP_VIAS = ((28.75, 8.575), (30.4, 8.575), (28.75, 9.845), (30.4, 9.845))
# pull-ups at the module (51k to 3V3) and the clock's DNP capacitor: (ref, pad on the line, its 3V3 via)
PULL = {'D2': ('R311', 2, (26.33, 4.765)), 'D3': ('R312', 2, (27.5, 6.035)), 'CMD': ('R308', 2, (26.45, 7.305)),
        'D0': ('R309', 2, (26.45, 11.115)), 'D1': ('R310', 2, (30.85, 11.115))}

PLACE = {
    "C301": (15.75, 28.4, 180), "C302": (12.9, 28.4, 0), "C303": (27.35, 12.6, 0), "C304": (27.6, 9.845, 0),
    "R301": (29.45, 12.6, 0), "R308": (27.6, 7.305, 0),
    "R309": (27.6, 11.115, 0), "R310": (29.7, 11.115, 180), "R311": (27.42, 4.765, 0), "R312": (28.7, 6.035, 0),
    "R313": (4.5, 18.3, 0), "R314": (4.5, 19.45, 180), "R315": (29.6, 15.95, 0), "R316": (31.7, 15.95, 0),
    "TP301": (31.95, 13.45, 0), "TP302": (4.6, 2.15, 0), "TP303": (8.4, 28.6, 0), "TP304": (6.2, 28.6, 0),
    "TP305": (4.55, 6.05, 0), "TP306": (4.55, 23.8, 0), "TP307": (16.5, 31.1, 0), "U2": (16.6, 13, 180),
    "U10": (30.5, 2.9, 0), "C115": (33.05, 2.9, 90), "R124": (29.7, 14.6, 180),
}
PLACE.update({SER[n]: (32.1, ROW[n], 180) for n in ORDER})
ZONES = []
# pads with a via of their own net inside (JLCPCB fills and caps vias on six layers)
VIA_IN_PAD = [("U2", "1"), ("U2", "2"), ("U2", "4"), ("U2", "5"), ("U2", "24"), ("U2", "25"),
              ("U2", "30"), ("U2", "32"), ("TP301", "1"), ("TP302", "1"), ("TP303", "1"), ("TP304", "1"),
              ("TP307", "1"), ("TP206", "1"), ("C303", "2"), ("R301", "1"), ("R315", "1"), ("R316", "2")]
# the autorouter puts no via over the In2 lanes (0.3 mm beyond the tracks)
_E = 0.3 + W50_IN / 2
NO_VIA = [(XCH['D1'] - _E, YB['D2'] - _E, EXIT['D2'][0] + _E, EXIT['D3'][1] + _E),   # channel
          (XD['D2'] - _E, YB['D2'] - _E, EXIT['D2'][0] + _E, YB['D1'] + BH + _E),   # band
          (XV - _E, YB['D2'] - _E, XD['D1'] + _E, ROW['D1'] + _E)]          # descent and rows
NO_F = [(8.5, 2.4, 24.2, 22.4)]     # the module's body between its pad columns

# ---- the C5's control lines: F.Cu north from the ring's exits at y 12.5, west in the F.Cu band, down to B.Cu at
# a row of vias (from the east EN, BOOT, RXD, TXD, so that no line crosses another on its layer)
CEXIT = {'TXD': (43.175, 12.5), 'RXD': (43.525, 12.5), 'BOOT': (43.875, 12.5), 'EN': (44.225, 12.5)}
CNET = {'TXD': '/C5_U0TXD', 'RXD': '/C5_U0RXD', 'BOOT': '/C5_BOOT', 'EN': '/C5_EN'}
CBAND = {'EN': 3.30, 'BOOT': 3.55, 'RXD': 3.80, 'TXD': 4.05}        # F.Cu band, west (north of the guard vias)
CVIA = {'EN': (36.2, 3.2), 'BOOT': (35.6, 2.15), 'RXD': (35.0, 2.95), 'TXD': (34.4, 2.55)}
X_RXD, X_TXD = 8.0, 7.1          # B.Cu trunks under the module's west column: vias in pads 24 and 25
X_EN = 36.2                      # EN on B.Cu south to the SE corner, west at the test pad's y
EN_F = 13.3                      # EN on F.Cu from TP301 west, and down x 26.0 into pad 3
X_EN_F = 26.0
Y_PEN = 15.54                    # P4_EN on B.Cu from the ring's via (35.62, 15.54) west
Y_MTDI = 16.35                   # MTDI on B.Cu from the via in pad 5 east to R315 / R316
X_SUP = 29.563                   # SUP_RESET_N on B.Cu from U10 pin 2 south to R124
X_WAKE = 17.7                    # C5_WAKE on B.Cu south to TP307


def bulged(pts, s):
    """A westward horizontal run with the bulges: each bulge steps the line by s (y) and back."""
    (x0, y), (x1, _) = pts
    out = [(x0, y)]
    for xb in sorted(BULGES, reverse=True):
        if x1 < xb - BF - BH < xb + BF + BH < x0:
            out += [(xb + BF + BH, y), (xb + BF, y + s), (xb - BF, y + s), (xb - BF - BH, y)]
    return out + [(x1, y)]


def sdio_in2(n):
    pts = [EXIT[n]] + JOG.get(n, []) + [(XCH[n], YB[n])]
    s = 0.0 if n == 'CLK' else (-BH if ORDER.index(n) < ORDER.index('CLK') else BH)
    pts += bulged([(XCH[n], YB[n]), (XD[n], YB[n])], s)[1:]
    return pts + [(XD[n], ROW[n]), (XV, ROW[n])]


def guard(g, side):
    pts = [g['start']] + ([g['via']] if g['via'] else []) + [(g['x'], g['y'])]
    run = [(g['x'], g['y'])]
    for xb in sorted(BULGES, reverse=True):
        yv = GVY[side]
        run += [(xb + 0.30, g['y']), (xb + 0.17, yv), (xb, yv), (xb - 0.17, yv), (xb - 0.30, g['y'])]
    pts += run[1:] + [(g['xd'], g['y']), (g['xd'], g['yr'])]
    ex, ey = g['end']
    d = abs(ey - g['yr'])
    return pts + [(ex + d, g['yr']), (ex, ey)]


def control(plan, pad):
    gv = lambda net, x, y: plan.via(net, x, y, *GVIA)
    for k in ('EN', 'BOOT', 'RXD', 'TXD'):
        (x0, y0), (vx, vy) = CEXIT[k], CVIA[k]
        plan.track(CNET[k], 'F.Cu', W, [(x0, y0), (x0, CBAND[k]), (vx, CBAND[k]), (vx, vy)])
        gv(CNET[k], vx, vy)
    # B.Cu bundle west under U10 and the module
    tp302, p15 = pad('TP302', 1), pad('U2', 15)
    plan.track('/C5_BOOT', 'B.Cu', W, [CVIA['BOOT'], tp302])
    gv('/C5_BOOT', *tp302)
    plan.track('/C5_BOOT', 'F.Cu', W, [tp302, (6.4, 3.95), (6.4, 5.15), (6.65, p15[1]), p15])
    p24, p25, tp303, tp304 = pad('U2', 24), pad('U2', 25), pad('TP303', 1), pad('TP304', 1)
    v24, v25 = (X_RXD, p24[1]), (X_TXD, p25[1])
    plan.track('/C5_U0RXD', 'B.Cu', W, [CVIA['RXD'], (X_RXD, CVIA['RXD'][1]), v24,
                                         (X_RXD, tp303[1] - (tp303[0] - X_RXD)), tp303])
    plan.track('/C5_U0TXD', 'B.Cu', W, [CVIA['TXD'], (X_TXD, CVIA['TXD'][1]), v25,
                                         (X_TXD, tp304[1] - (X_TXD - tp304[0])), tp304])
    for net, v in (('/C5_U0RXD', v24), ('/C5_U0TXD', v25), ('/C5_U0RXD', tp303), ('/C5_U0TXD', tp304)):
        gv(net, *v)
    # EN: B.Cu south, TP301 (via in its pad), the RC on F.Cu, down x 26.0 into pad 3
    tp301, p3 = pad('TP301', 1), pad('U2', 3)
    plan.track('/C5_EN', 'B.Cu', W, [CVIA['EN'], (X_EN, tp301[1]), tp301])
    gv('/C5_EN', *tp301)
    plan.track('/C5_EN', 'F.Cu', W, [tp301, (tp301[0] - (tp301[1] - EN_F), EN_F), (X_EN_F, EN_F),
                                      (X_EN_F, p3[1]), p3])
    for ref, num in (('R301', 2), ('C303', 1)):
        a = pad(ref, num)
        plan.track('/C5_EN', 'F.Cu', W, [a, (a[0], EN_F)])
    a = pad('C303', 2)
    gv('GND', *a)
    a = pad('R301', 1)
    plan.via('3V3', *a, *V33)


def supervisor(plan, pad):
    gv = lambda net, x, y: plan.via(net, x, y, *GVIA)
    p1, p2, p3 = pad('U10', 1), pad('U10', 2), pad('U10', 3)
    c1, c2 = pad('C115', 1), pad('C115', 2)
    plan.track('GND', 'F.Cu', WS, [p1, (28.75, 1.55)])
    gv('GND', 28.75, 1.55)
    plan.track('GND', 'F.Cu', WS, [c2, (c2[0], 1.65)])
    gv('GND', c2[0], 1.65)
    plan.track('3V3', 'F.Cu', WS, [p3, (32.3, p3[1]), (32.3 + c1[1] - p3[1], c1[1]), c1, (c1[0], 4.0)])
    plan.via('3V3', c1[0], 4.0, *V33)
    # SUP_RESET_N: pin 2 -> via -> B.Cu south -> via beside R124 pad 1
    r1, r2 = pad('R124', 1), pad('R124', 2)
    plan.track('/power/SUP_RESET_N', 'F.Cu', W, [p2, (X_SUP, 4.5)])
    gv('/power/SUP_RESET_N', X_SUP, 4.5)
    vy = r1[1] - 0.75
    plan.track('/power/SUP_RESET_N', 'B.Cu', W, [(X_SUP, 4.5), (X_SUP, vy - (r1[0] - X_SUP)), (r1[0], vy)])
    gv('/power/SUP_RESET_N', r1[0], vy)
    plan.track('/power/SUP_RESET_N', 'F.Cu', W, [(r1[0], vy), r1])
    # P4_EN: from the ring's B.Cu via at C239 west, up in TP206's pad, F.Cu to R124 pad 2
    tp = pad('TP206', 1)
    plan.track('/P4_EN', 'B.Cu', W, [(35.62, Y_PEN), (tp[0] + (Y_PEN - tp[1]), Y_PEN), tp])
    gv('/P4_EN', *tp)
    plan.track('/P4_EN', 'F.Cu', W, [tp, (tp[0] + 0.5, r2[1]), r2])


def straps(plan, pad):
    gv = lambda net, x, y: plan.via(net, x, y, *GVIA)
    # C5_WAKE: the ring's B.Cu end (32.7, 17.35) -> via in pad 4 -> under the module -> TP307
    p4, tp = pad('U2', 4), pad('TP307', 1)
    v4 = (p4[0] + 0.5, p4[1])
    plan.track('/C5_WAKE', 'B.Cu', W, [(32.7, 17.35), (v4[0] + (p4[1] - 17.35), 17.35), v4, (22.0, p4[1]),
                                        (X_WAKE, p4[1] + 22.0 - X_WAKE), (X_WAKE, tp[1] - (X_WAKE - tp[0])), tp])
    gv('/C5_WAKE', *v4)
    gv('/C5_WAKE', *tp)
    # MTDI: via in pad 5, B.Cu east to the via between R315 pad 2 and R316 pad 1
    p5, a, b = pad('U2', 5), pad('R315', 2), pad('R316', 1)
    v5, vm = (p5[0] + 0.5, p5[1]), ((a[0] + b[0]) / 2, a[1])
    plan.track('/wifi/C5_STRAP_MTDI', 'B.Cu', W, [v5, (v5[0] + (v5[1] - Y_MTDI), Y_MTDI),
                                                   (vm[0] - (Y_MTDI - vm[1]), Y_MTDI), vm])
    gv('/wifi/C5_STRAP_MTDI', *vm)
    plan.track('/wifi/C5_STRAP_MTDI', 'F.Cu', W, [a, b])
    gv('/wifi/C5_STRAP_MTDI', *v5)
    plan.via('3V3', *pad('R315', 1), *V33)
    gv('GND', *pad('R316', 2))
    # GPIO27: pad 18 -> TP305
    p18, t = pad('U2', 18), pad('TP305', 1)
    plan.track('/wifi/C5_STRAP_GPIO27', 'F.Cu', W, [p18, (6.3, p18[1]), (6.3 - (p18[1] - 7.96), 7.96),
                                                     (t[0] + 0.5, t[1] + 0.5), t])
    # GPIO25: pad 26 -> R314 pad 1 -> R313 pad 2 (both DNP)
    p26, a, b = pad('U2', 26), pad('R314', 1), pad('R313', 2)
    plan.track('/wifi/C5_STRAP_GPIO25', 'F.Cu', W, [p26, (a[0], p26[1]), a, b])
    a = pad('R313', 1)
    plan.track('3V3', 'F.Cu', WS, [a, (a[0], a[1] - 0.7)])
    plan.via('3V3', a[0], a[1] - 0.7, *V33)
    a = pad('R314', 2)
    plan.track('GND', 'F.Cu', WS, [a, (a[0], a[1] + 0.75)])
    gv('GND', a[0], a[1] + 0.75)
    # GPIO26: pad 27 -> TP306
    p27, t = pad('U2', 27), pad('TP306', 1)
    plan.track('/wifi/C5_STRAP_GPIO26', 'F.Cu', W, [p27, (5.3, p27[1]), (5.3, t[1] - 0.75), (t[0] + 0.5, t[1] - 0.5), t])


def supply(plan, pad):
    gv = lambda net, x, y: plan.via(net, x, y, *GVIA)
    p1, p2 = pad('U2', 1), pad('U2', 2)
    gv('GND', p1[0] + 0.5, p1[1])
    plan.via('3V3', p2[0] + 0.5, p2[1], *V33)
    for n in (30, 32):
        gv('GND', *pad('U2', n))
    p28 = pad('U2', 28)
    plan.track('GND', 'F.Cu', WS, [p28, (6.2, p28[1])])
    gv('GND', 6.2, p28[1])
    a, b = pad('C301', 1), pad('C301', 2)
    plan.track('3V3', 'F.Cu', WS, [a, (a[0], a[1] + 1.1)])
    plan.via('3V3', a[0], a[1] + 1.1, *V33)
    plan.track('GND', 'F.Cu', WS, [b, (b[0], b[1] + 1.1)])
    gv('GND', b[0], b[1] + 1.1)
    a, b = pad('C302', 1), pad('C302', 2)
    plan.track('3V3', 'F.Cu', WS, [a, (a[0], a[1] - 0.7)])
    plan.via('3V3', a[0], a[1] - 0.7, *V33)
    plan.track('GND', 'F.Cu', WS, [b, (b[0], b[1] - 0.7)])
    gv('GND', b[0], b[1] - 0.7)


def build(pad):
    plan = route.Plan()
    for n in ORDER:
        net, c5 = '/SDIO_' + n, '/wifi/SDIO_' + n + '_C5'
        r = SER[n]
        p1, p2, q = pad(r, 1), pad(r, 2), pad('U2', C5PAD[n])
        assert abs(p1[1] - ROW[n]) < 1e-3 and abs(q[1] - ROW[n]) < 1e-3, (n, p1, q)
        plan.track(net, 'In2.Cu', W50_IN, sdio_in2(n))
        plan.via(net, XV, ROW[n], *VIA)
        plan.track(net, 'F.Cu', W50, [(XV, ROW[n]), p1])
        plan.track(c5, 'F.Cu', W50, [p2, q])
        if n in PULL:
            ref, num, v = PULL[n]
            a = pad(ref, num)
            plan.track(c5, 'F.Cu', W50, [a, (a[0], ROW[n])])
            b = pad(ref, 3 - num)
            plan.track('3V3', 'F.Cu', WS, [b, v])
            plan.via('3V3', *v, *V33)
    a = pad('C304', 1)
    plan.track('/wifi/SDIO_CLK_C5', 'F.Cu', W50, [a, (a[0], ROW['CLK'])])
    # ground: the column, the guards and their vias, the F.Cu strips
    for y in YG:
        plan.via('GND', XV, y, *GVIA)
    for g, side in ((GUARD_S, 'S'), (GUARD_N, 'N')):
        plan.track('GND', 'In2.Cu', GW, guard(g, side))
        if g['via']:
            plan.via('GND', *g['via'], *GVIA)
        for xb in BULGES:
            plan.via('GND', xb, GVY[side], *GVIA)
    plan.track('GND', 'F.Cu', STRIP_W, list(STRIP_N))
    plan.track('GND', 'F.Cu', STRIP_W, list(STRIP_S))
    for v in STRIP_VIAS:
        plan.via('GND', *v, *GVIA)
    control(plan, pad)
    supervisor(plan, pad)
    straps(plan, pad)
    supply(plan, pad)
    return plan
