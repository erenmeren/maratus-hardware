"""Static screening only. Currents in amperes, resistors in ohms unless marked."""
from itertools import product
from math import exp, log

PHY = .080        # U17, assumed 60 mA for PHY plus 20 mA for P4 I/O
I33_FIXED = .430+.403+.030+.005+.050  # P4, C5, panel, IOVCC, other
BACKLIGHT = .310
# U19's peak at full digital level into 6.8 ohm (check_power.py): the Dock does not hold the sound down.
AUDIO = .500
# Light line: average current of all LEDs (REVD_LIGHT_MA in revd_dock.h). It has its own converter in the Dock.
LIGHT = 1.0
CORE_LIMIT = 2.00  # lowest limit of the Core's U6 (TPS2121, R115 44.2k)


# Dock boards. R124/R125 (R128/R129) set the converters' output, R122/R123 (R126/R127) their enable (kOhm, 1 %); JST PH: 2 A per
# contact (jst_ePH.pdf p.1); TPS62933: 3 A (tps62933.pdf p.5). R104 on the contact board sets the light switch's limit.
FB, EN, ILIM = (53.6, 10.), (100., 21.5), 23.2
# Input switch U11, TPS259474A (tps25947.pdf p.9): R130 over R134 opens it, C134 (uF) late; R131 over R132 cuts, at once. R133 in kOhm, its
# resistance with TJ up to 125 C.
OPEN, OPEN_C, CUT, IN_ILM, SWITCH_R = (499., 97.6), 10., (499., 60.4), 1.2, .045
WIRE_LIMIT, CONVERTER_LIMIT = 2., 3.
PD_VOLTS, PD_AMPS = (8.55, 9., 9.45), 2.                  # the 9 V PDO, +/-5 %, and the least current U8 accepts (R121)
CABLE = .25                                               # ohm of a 1.5 m USB-C cable and its contacts, both ways: 0.75 V at 3 A (USB Type-C)
CONVERTER_EFF = .90                                       # assumed; tps62933.pdf p.12 Figures 8-21 to 8-23 show about 95 % (sister parts, 5 V out, 6 and 12 V in, 1 to 2 A)


def output_range():
    """TPS62933: VFB 0.788 to 0.812 V from 0 to 85 C, 0.15 uA into FB (tps62933.pdf p.6)."""
    v = [r*(1+FB[0]*a/(FB[1]*b))+s*.15e-3*FB[0]*a for r, a, b, s in product((.788,.812), (.99,1.01), (.99,1.01), (-1,1))]
    return min(v), .8*(1+FB[0]/FB[1]), max(v)


def enable_range(rising):
    """Voltage behind U11 at which a converter starts (rising) or stops (tps62933.pdf p.6): lowest, nominal, highest. TI gives no lowest
    start and no highest stop. The pull-up currents, 0.7 and 1.4 uA typical, are left out of the highest start and doubled in the lowest stop."""
    k = [1+EN[0]*a/(EN[1]*b) for a, b in product((.99,1.01), (.99,1.01))]
    if rising:
        return None, 1.21*(1+EN[0]/EN[1])-.7e-3*EN[0], 1.28*max(k)
    return 1.1*min(k)-4.2e-3*EN[0]*1.01, 1.17*(1+EN[0]/EN[1])-2.1e-3*EN[0], None


def light_limit():
    """TPS2553 current limit in A, lowest and highest, R104 1 % (tps2553.pdf p.16 equations 1 and 3)."""
    return 25.23/(ILIM*1.01)**1.016, 22.98/(ILIM*.99)**.94


def switch_window(name):
    """Volts at J1, lowest, nominal and highest, at which U11 opens ('on'), closes ('off'), cuts a voltage that is too high ('over') and
    comes back from it ('back'). Thresholds and 0.1 uA into each pin: tps25947.pdf p.9; resistors 1 %. 'on' and 'off' are the levels for a
    voltage that stays: C134 makes both late (open_delay)."""
    a, b = OPEN if name in ('on', 'off') else CUT
    level = (1.183, 1.20, 1.223) if name in ('on', 'over') else (1.076, 1.09, 1.116)
    v = [t+a*ka*(t/(b*kb)+i) for t, ka, kb, i in product((level[0], level[2]), (.99, 1.01), (.99, 1.01), (-1e-4, 1e-4))]
    return min(v), level[1]*(a+b)/b, max(v)


def open_delay():
    """Seconds from the start of the step 5 V to 9 V until U11 opens: shortest, nominal, longest. The step is instant, which is the shortest case
    for U11; a slow ramp only adds. Shortest: from 5.5 V to 9.45 V with C134 at 70 % (10 % tolerance, 15 % X5R, 1.5 V, age). Longest: plugged into
    a source that is at 8.55 V at once, C134 empty and at 110 %."""
    def t(start, end, c, ka=1., kb=1., level=1.20, i=0.):
        a, b = OPEN[0]*ka, OPEN[1]*kb
        pin = lambda v: (v/a+i)*a*b/(a+b)
        return a*b/(a+b)*OPEN_C*c*1e-3*log((pin(end)-pin(start) if start else pin(end))/(pin(end)-level))
    corners = list(product((.99, 1.01), (.99, 1.01), (1.183, 1.223), (-1e-4, 1e-4)))
    return min(t(5.5, 9.45, .7, *k) for k in corners), t(5., 9., 1.), max(t(0, 8.55, 1.1, *k) for k in corners)


def dip_time():
    """Seconds that J1 has to stay at 5 V after 9 V until U11 closes: shortest, nominal, longest. A shorter dip brings no new delay. Shortest: from
    8.05 V (8.55 V less the cable at 2 A) to 4.75 V with C134 at 70 %. Longest: from 9.45 V to 5.5 V with C134 at 110 %."""
    def t(start, end, c, ka=1., kb=1., level=1.09, i=0.):
        a, b = OPEN[0]*ka, OPEN[1]*kb
        pin = lambda v: (v/a+i)*a*b/(a+b)
        return a*b/(a+b)*OPEN_C*c*1e-3*log((pin(start)-pin(end))/(level-pin(end)))
    corners = list(product((.99, 1.01), (.99, 1.01), (1.076, 1.116), (-1e-4, 1e-4)))
    return min(t(8.05, 4.75, .7, *k) for k in corners), t(9., 5., 1.), max(t(9.45, 5.5, 1.1, *k) for k in corners)


def highest_on_the_way(volts, ramp=.285):
    """Highest voltage at U11's enable pin when a source that stood at 5.5 V rises to `volts` within `ramp` s (USB PD's longest) and passes the highest
    cut level: below 1.183 V U11 has not opened. C134 at 70 %, resistors 1 %, 0.1 uA into the pin."""
    slope, top = (volts-5.5)/ramp, switch_window('over')[2]
    levels = []
    for ka, kb in product((.99, 1.01), (.99, 1.01)):
        a, b = OPEN[0]*ka, OPEN[1]*kb
        share, tau = b/(a+b), a*b/(a+b)*OPEN_C*.7e-3
        levels.append(share*(top-slope*tau*(1-exp(-(top-5.5)/slope/tau)))+1e-4*a*b/(a+b))
    return max(levels)


def switch_limit():
    """Amperes at which U11 cuts after 1.8 ms: tps25947.pdf p.30 equation 5, spread as at 1.65 kOhm and 750 Ohm (p.9), R133 1 %."""
    i = 3.334/IN_ILM
    return i*1.8/2.028/1.01, i, i*4.84/4.452/.99


def input_amps(watts, source):
    """Current from the charger that delivers `watts` behind the cable and U11, the volts at J1 and behind U11."""
    r = CABLE+SWITCH_R
    i = (source-(source**2-4*r*watts)**.5)/(2*r)
    return i, source-CABLE*i, source-r*i


def load(vsys, eff, brightness, tone):
    return PHY + AUDIO*tone + 3.3*(I33_FIXED+BACKLIGHT*brightness)/(eff*vsys)
