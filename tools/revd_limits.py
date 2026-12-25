"""Static screening only. Currents in amperes, resistors in ohms unless marked."""
from itertools import product

QUIESCENT = .005  # allocation for the CC logic after the eFuse
PHY = .080        # U17, assumed 60 mA for PHY plus 20 mA for P4 I/O
I33_FIXED = .430+.403+.030+.005+.050  # P4, C5, panel, IOVCC, other
BACKLIGHT = .310
# U19's peak at full digital level into 6.8 ohm (check_power.py): the Dock does not hold the sound down.
AUDIO = .500
# Light line on the Dock, fed through the Core (U6, U9, rear contact b12): average current of all LEDs: REVD_LIGHT_MA in revd_dock.h.
LIGHT = .100
CORE_LIMIT = 2.00  # lowest limit of the Core's U6 (TPS2121, R115 44.2k)


def spring_limits():
    """TI SLVS841G equations 1-3, TPS2553 DBV 19.1 kΩ at 1%."""
    return tuple(k/(19.1*f)**e/1000 for k, f, e in
                 [(25230, 1.01, 1.016), (23950, 1, .977), (22980, .99, .94)])


def source_limits(boost):
    """TI SLVSE57C equation 4. Sensitivity ±8%, NOT guaranteed between specified test points.
    Include up to 0.1 Ω for an enhanced Q3 and independent 1% resistor endpoints.
    """
    def current(r115, r119, rds):
        return .040 + 2000*(1/r115 + (1/(r119+rds) if boost else 0))
    values = [current(1540*a, 1500*b, r) for a,b,r in product((.99,1.01),(.99,1.01),(0,.1))]
    return min(values)*.92, current(1540,1500,0), max(values)*1.08


def load(vsys, eff, brightness, tone, light=0.):
    return PHY + AUDIO*tone + light + 3.3*(I33_FIXED+BACKLIGHT*brightness)/(eff*vsys)
