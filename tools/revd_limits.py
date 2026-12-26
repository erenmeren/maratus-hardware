"""Static screening only. Currents in amperes, resistors in ohms unless marked."""
from itertools import product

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
# Input switch U11, TPS259474A (tps25947.pdf p.9): R130, R131, R132 in kOhm, R133 in kOhm, its resistance with TJ up to 125 C.
WINDOW, IN_ILM, SWITCH_R = (402., 28., 52.3), 1.2, .045
WIRE_LIMIT, CONVERTER_LIMIT = 2., 3.
PD_VOLTS, PD_AMPS = (8.55, 9., 9.45), 2.                  # the 9 V PDO, +/-5 %, and the least current U8 accepts (R121)
CABLE = .25                                               # ohm of a 1.5 m USB-C cable and its contacts, both ways: 0.75 V at 3 A (USB Type-C)
CONVERTER_EFF = .90                                       # assumed; tps62933.pdf p.11 Figure 8-21/22 shows about 94 % at 12 V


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
    comes back from it ('back'). Thresholds and 0.1 uA into each pin: tps25947.pdf p.9; resistors 1 %."""
    a, b, c = WINDOW
    level = (1.183, 1.20, 1.223) if name in ('on', 'over') else (1.076, 1.09, 1.116)
    v = []
    for t, ka, kb, kc, i, j in product((level[0], level[2]), *[(.99, 1.01)]*3, (-1e-4, 1e-4), (-1e-4, 1e-4)):
        ra, rb, rc = a*ka, b*kb, c*kc
        if name in ('on', 'off'):                         # the pin sits above R131
            v.append(t+ra*((t+j*rc)/(rb+rc)+i))
        else:
            v.append(t+(t/rc+j)*(ra+rb)+i*ra)
    return min(v), level[1]*(a+b+c)/((b+c) if name in ('on', 'off') else c), max(v)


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
