#!/usr/bin/env python3
"""Full-duty backlight budget. Inputs are listed in reports/rev-d/README.md."""
import csv
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def analyse():
    with (ROOT/'reports/rev-d/assembly.csv').open() as f:
        parts = {r['ref']:r for r in csv.DictReader(f) if r['board']=='core' and r['fit']=='SMT'}
    for ref,mpn in {'D401':'MBR0540T1G','L401':'LPS4018-472MRC','C404':'CL21B105KBFNNNE',
                    'U8':'TPS61169DCKR','R409':'0603WAF562KT5E'}.items():
        if parts[ref]['MPN']!=mpn:
            raise ValueError(f'Recalculate limits for {ref}')
    # TI SNVSA40B p.5 at 100% and TA >=25 C. Include either sign of IFB as uncertainty.
    # Startek v1.2 §5.4 has no maximum. 40 mA is our lifetime target.
    r = float(parts['R409']['value'].split('R')[0])
    bias = .0025  # mA
    tol, tcr, delta = .01, 200e-6, 60
    print('Startek 35 mA minimum at rated brightness. 40 mA typical, used as lifetime target.')
    print('TI full duty VREF 188..220 mV, TA >=25 C, FB bias allowance 2.5 uA.')
    rmin = 220 / (40-bias) / (1-tol)
    rmax = 188 / (35+bias) / (1+tol)
    print(f'REVIEW R409 would need >= {rmin:.3f} ohm for the 40 mA target and <= {rmax:.3f} ohm for 35 mA.')
    for dt in [0,delta]:
        lo = 188/(r*(1+tol)*(1+tcr*dt))-bias
        hi = 220/(r*(1-tol)*(1-tcr*dt))+bias
        print(f'{r:g} ohm +/-1%, temperature change {dt} K at +/-200 ppm/K. {lo:.3f}..{hi:.3f} mA.')
    print('Check LED current and luminance on real parts across temperature. No extrapolation of VREF below 25 C.')
    # TI eqs 3-6. The CCM expression becomes conservative for a triangular
    # discontinuous inductor current. Include R410 parallel discharge in IOUT.
    bleed = float(parts['R410']['value'].split('k')[0])*1000
    L, f = 4.7e-6*.8, .75e6
    vmax = 39
    print('Estimate only. Vin endpoints 3.0/3.6 V, L at -20%, f=750 kHz, forward LED voltage 18.6 V typical.')
    print('21 V LED drop, 75/85% efficiency and effective C are sensitivity cases, not panel limits.')
    print('VF V  efficiency   peak A  ripple mV at Ceff = 1 / 0.5 / 0.25 uF')
    for vf,eff in product([18.6,21.0],[.75,.85]):
        out = vf+.220
        current = hi/1e3+out/bleed
        peak = max(out*current/(vin*eff)+vin*(1-vin/out)/(2*L*f) for vin in (3.,3.6))
        ripple = [1e3*(1-3/out)*current/(f*c*1e-6) for c in (1,.5,.25)]
        print(f'{vf:4.1f}   {eff:.2f}        {peak:.3f}       '+ ' / '.join(f'{v:.1f}' for v in ripple))
        if peak>=min(1.,1.2,1.8):
            raise ValueError('Review steady-state L401, D401 and switch peaks')
    print('L401 Isat 1.8 A at 10% L reduction, 25 C. U8 current limit min 1.2 A at DMAX up to TA 85 C.')
    print('REVIEW D401 1 A repetitive rating specified with 20 kHz square wave at TC 115 C. '
          'No MHz diode qualification or burst, startup and open-load simulation.')
    print(f'REVIEW D401 40 V rating leaves {40-vmax} V above maximum SW overvoltage trip. '
          'Check ringing and reverse stress during open LED fault on a fixture.')
    print('Panel connection is fixed before applying power. Measure C404 residual charge after shutdown.')


if __name__=='__main__':
    analyse()
