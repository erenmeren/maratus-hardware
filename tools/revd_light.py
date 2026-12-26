#!/usr/bin/env python3
"""The light line at its full average current: LED current, pulses, voltage at the strip and an estimate of its heat.

The LED figures are those of a 0807 WS2812 type (Waveshare's copy of the data sheet: 12 mA per colour, 36 mA white) and are not
the bought strip's. The heat is a fin calculation with assumed film coefficients: tens of kelvin, not a few. Measure both.
"""
import math

import revd_limits as limits

LEDS, COLOUR = 50, .012                                    # in the channel; A per colour
RING = .334                                                # m, the channel's length
C104, ESR = 470e-6*.8, .018                                # 6TPE470MI, -20 %
WALL, K_PLASTIC, CHANNEL, FILM = .0022, .2, .005, (8., 12.)  # m, W/mK, m, W/m2K
SLOTS, REACH, K_TAPE, T_TAPE = 6*.026, .025, 200., .1e-3        # tape: length of all slots, reach below them, W/mK, thickness; m
HEAT = .8                                                  # assumed share of the electric power that stays as heat


def rise(watts, film, tape=False):
    """Strip above the room: heat leaves through the shell's outside at the channel and a fin on both sides of it. The aluminium tape goes
    through six slots and sticks to the shell's inside below them: it warms the wall over its length (what the wall's own fin covers
    already is left out) and the Dock's air, which is taken as halfway between tape and room."""
    fin = math.sqrt(K_PLASTIC*WALL/film)
    through = film/(1+film*WALL/K_PLASTIC)
    out = RING*(CHANNEL+2*fin)*through
    if tape:
        m = math.sqrt((through+film/2)/(K_TAPE*T_TAPE))
        eff = math.tanh(m*REACH)/(m*REACH)
        out += SLOTS*eff*((REACH-fin)*through+REACH*film/2)
    return HEAT*watts/out


def main():
    lo, hi = limits.light_limit()
    vlow, vtyp, _ = limits.output_range()
    print(f'{LEDS} LEDs, {COLOUR*1000:.0f} mA per colour. Supply for all LEDs together {limits.LIGHT:.2f} A on average, limit {lo:.2f} to {hi:.2f} A.')
    if lo <= limits.LIGHT:
        raise ValueError('light switch limits below the promised current')
    print('look                      A     W    W/m   strip above the room, K (film 12 / 8 W/m2K), with the aluminium tape')
    for name, share in (('one colour, full', 1), ('rainbow, full', 1.5), ('white, 1.00 A (56 %)', limits.LIGHT/LEDS/COLOUR), ('0.5 A', .5/LEDS/COLOUR), ('0.3 A', .3/LEDS/COLOUR)):
        i = LEDS*COLOUR*share
        w = i*vtyp
        print(f'{name:22} {i:5.2f} {w:5.1f} {w/RING:6.1f}   {rise(w,FILM[1]):4.0f} / {rise(w,FILM[0]):3.0f}      {rise(w,FILM[1],True):4.0f} / {rise(w,FILM[0],True):3.0f}')
        if i > limits.LIGHT + 1e-9:
            raise ValueError(name)
    print('LEDs pulse. If all pulse together, C104 delivers what the switch does not (white at 1.00 A on average, 1.80 A in the pulse):')
    peak = LEDS*COLOUR*3
    for hz in (4000, 2000, 400):
        on = limits.LIGHT/peak/hz
        print(f'  {hz} Hz: C104 falls by {(peak-lo)*(on/C104+ESR):.2f} V')
    v = vlow-limits.LIGHT*(.135+2*(.015+.020)+.010)        # switch, two wires with contacts out and back, board copper
    print(f'Lowest voltage at J2 at 1.00 A {v:.2f} V (switch 135 mOhm, tps2553.pdf; wires and contacts assumed 35 mOhm each way).')
    print('No statement on the bought strip: its current, its pulse rate, its limit in degrees and the shell are to be measured.')


if __name__ == '__main__':
    main()
