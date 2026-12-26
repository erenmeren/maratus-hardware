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
FB, EN, ILIM = (53.6, 10.), (100., 19.6), 23.2
WIRE_LIMIT, CONVERTER_LIMIT = 2., 3.
PD_VOLTS, PD_AMPS = (8.55, 9., 9.45), 2.                  # the 9 V PDO, +/-5 %, and the least current U8 accepts (R121)
CABLE = .25                                               # ohm of a 1.5 m USB-C cable and its contacts, both ways: 0.75 V at 3 A (USB Type-C)
CONVERTER_EFF = .90                                       # assumed; tps62933.pdf p.11 Figure 8-21/22 shows about 94 % at 12 V


def output_range():
    """TPS62933: VFB 0.788 to 0.812 V from 0 to 85 C, 0.15 uA into FB (tps62933.pdf p.6)."""
    v = [r*(1+FB[0]*a/(FB[1]*b))+s*.15e-3*FB[0]*a for r, a, b, s in product((.788,.812), (.99,1.01), (.99,1.01), (-1,1))]
    return min(v), .8*(1+FB[0]/FB[1]), max(v)


def enable_range(rising):
    """Input voltage at which a converter starts (rising) or stops (tps62933.pdf p.6): lowest, nominal, highest. TI gives no lowest
    start and no highest stop. The pull-up currents, 0.7 and 1.4 uA typical, are left out of the highest start and doubled in the lowest stop."""
    k = [1+EN[0]*a/(EN[1]*b) for a, b in product((.99,1.01), (.99,1.01))]
    if rising:
        return None, 1.21*(1+EN[0]/EN[1])-.7e-3*EN[0], 1.28*max(k)
    return 1.1*min(k)-4.2e-3*EN[0]*1.01, 1.17*(1+EN[0]/EN[1])-2.1e-3*EN[0], None


def light_limit():
    """TPS2553 current limit in A, lowest and highest, R104 1 % (tps2553.pdf p.16 equations 1 and 3)."""
    return 25.23/(ILIM*1.01)**1.016, 22.98/(ILIM*.99)**.94


def input_amps(watts, source):
    """Current from the charger that delivers `watts` behind the cable, and the volts at J1."""
    i = (source-(source**2-4*CABLE*watts)**.5)/(2*CABLE)
    return i, source-CABLE*i


def load(vsys, eff, brightness, tone):
    return PHY + AUDIO*tone + 3.3*(I33_FIXED+BACKLIGHT*brightness)/(eff*vsys)
