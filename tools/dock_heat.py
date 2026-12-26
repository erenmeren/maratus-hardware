#!/usr/bin/env python3
"""The Dock's hardware cut-off for the light: at which board temperature U3 switches U2 off, with every tolerance, that an open TH101 does
the same, and what the Core reads at b9.

It says where TH101 is, on the contact board beside the strip's plug. How much warmer the strip and the shell are is to be measured.
"""
import itertools
import math

# murata_ntc_r44e.pdf p.17, NCP*XH103 (B 3380), ohm; p.9: 1 % at 25 C, B 1 % (3428 K up to 80 C)
TABLE = {-20: 68237, -15: 53650, -10: 42506, 0: 27219, 25: 10000, 50: 4161, 60: 3014, 70: 2228, 75: 1925, 80: 1669, 85: 1452, 90: 1268}
RISE = 3428
V33 = (3.20, 3.30, 3.40)                                   # the Core's 3V3 at a5, assumed 3 %
R106, R108, R109, R110 = 12e3, 100e3, 634e3, 100e3
SENSE = (.387, .3945, .400)                                # tps3700.pdf p.6: INA+ falling
OPEN = (.396, .400, .404)                                  # tps3700.pdf p.6: INB- rising
LEAK = 25e-9
LEAK_B = 15e-9                                             # tps3700.pdf p.6: INB-
VSYS = (4.36, 5.26)                                        # revd_paths.py: lowest and highest 5 V in the Core
R107 = R105 = 10e3
ON, OFF, EN_LEAK, VOL = 1.1, .66, .5e-6, .25               # tps2553.pdf 6.3, 6.5; tps3700.pdf p.6 at 3 mA


def ohms(t):
    points = sorted(TABLE.items())
    for (t0, r0), (t1, r1) in zip(points, points[1:]):
        if t <= t1 or t1 == points[-1][0]:
            f = (1/(t+273.15)-1/(t0+273.15))/(1/(t1+273.15)-1/(t0+273.15))
            return r0*(r1/r0)**f


def degrees(r):
    lo, hi = 25., 110.
    while hi-lo > 1e-4:
        mid = (lo+hi)/2
        lo, hi = (mid, hi) if ohms(mid) > r else (lo, mid)
    return lo


def trip(v33, r106, sense, leak=0., b9=None):
    """The thermistor's resistance at which U3 switches; b9: a voltage the Core drives there by mistake."""
    amps = (v33-sense)/r106+leak-sense/(R109+R110)+((b9-sense)/R108 if b9 is not None else 0)
    return sense/amps


def open_line():
    """An open TH101 has to pull the light off, a cold one must not: HEAT_SENSE at which OUTB acts against what it reaches."""
    act = [t*(1+R109*a/(R110*b))+s*LEAK_B*R109*a for t, a, b, s in itertools.product(OPEN, (.99, 1.01), (.99, 1.01), (-1, 1))]
    print(f'TH101 open: U3 acts at {OPEN[1]*(1+R109/R110):.2f} V on HEAT_SENSE, {min(act):.2f} to {max(act):.2f} V with all tolerances (3V3 held).')
    level = lambda v, r, ntc, leak: (v/r+leak)/(1/r+1/(R109+R110)+(1/ntc if ntc else 0))
    seen = [level(v, R106*a, None, s*LEAK) for v, a, s in itertools.product(V33, (.99, 1.01), (-1, 1))]
    cold = {t: max(level(V33[2], R106*.99, ohms(t)*1.03, LEAK) for _ in (0,)) for t in (0, -10, -15)}
    print(f'  Open, HEAT_SENSE is at {min(seen):.2f} V or more. The coldest board at 3.40 V: ' + ', '.join(f'{t} C {v:.2f} V' for t, v in cold.items()) + '.')
    if not (max(act) < min(seen) and max(cold[0], cold[-10]) < min(act)):
        raise ValueError(('open sensor', act, seen, cold))


def main():
    nominal = degrees(trip(V33[1], R106, SENSE[1]))
    worst = []
    for v, r, s, i, part, slope in itertools.product(V33, (.99, 1.01), SENSE, (-LEAK, LEAK), (.99, 1.01), (-.01, .01)):
        ohm = trip(v, R106*r, s, i)
        worst.append(degrees(ohm/part/math.exp(slope*RISE*(1/353.15-1/298.15))))
    low, high = min(worst), max(worst)
    print(f'U3 switches the light off at {nominal:.1f} C on the contact board, {low:.1f} to {high:.1f} C with all tolerances. On again about 1 K below.')
    if not 77 < low < high < 85:
        raise ValueError((low, high))
    for v in (0., 3.4):
        t = degrees(trip(V33[1], R106, SENSE[1], b9=v))
        print(f'  b9 driven to {v:.1f} V by mistake: {t:.1f} C.')
        if not 75 < t < 86:
            raise ValueError(t)
    open_line()
    lowest, highest = min(VSYS)*R105/(R105+R107)-EN_LEAK*R105/2, max(VSYS)*R105/(R105+R107)+EN_LEAK*R105/2
    print(f'U2 enable {lowest:.2f} to {highest:.2f} V while on (needs {ON} V), at most {VOL:.2f} V when U3 pulls it low (off below {OFF} V), '
          f'{max(VSYS)/R107*1000:.2f} mA into U3.')
    if lowest < ON*1.5 or VOL > OFF:
        raise ValueError('enable')
    print('b9 at the Core, 3.3 V: ' + ', '.join(f'{t} C {3300*ohms(t)/(ohms(t)+R106):.0f} mV' for t in (25, 50, 60, 70, 80)) +
          '. Above 3.0 V TH101 is open, below 0.2 V it is shorted: treat both as too hot.')
    print('TH101 shorted or 3V3 missing: the light stays off. TH101 open: U3 cuts too. A TH101 that has come off the hot side or drifted is not seen. Calculation, no measurement.')


if __name__ == '__main__':
    main()
