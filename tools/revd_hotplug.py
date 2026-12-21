#!/usr/bin/env python3
"""Cold attach to a live 5 V cable. Sensitivity model, not a TI eFuse macromodel.

D1 uses Vishay SMAJ5.0CA maximum breakdown and clamp data with an ideal
piecewise linear knee. Parasitic L, TVS delay, source foldback and contact
bounce are not modelled. VSAFE is a timing illustration only. A second
pulse with the eFuse already on needs a real board test.
"""
from itertools import product
from pathlib import Path
import csv
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'out/revd/hotplug'
REPORTS = ROOT / 'reports/rev-e'


def case(l_uh, r_ohm, c_uf, rise_us):
    # TI SLVSE57C section 7.6, dVdt NC. Delay and slope at 5 V are typical.
    # Voltage at U6 EN is calculated separately with opposite resistor corners.
    deck = f"""Dock J1, input before TPS259531, no load switching
V1 src 0 PWL(0 0 1u 0 {1+rise_us}u 5.25)
Rcable src a {r_ohm}
Lcable a vin {l_uh}u
Resr vin cap 0.010
Cin cap 0 {c_uf}u
Bclamp vin 0 I=max(0,(v(vin)-7.25)*43.5/1.95)
Ren vin 0 20k
Rdet vin 0 899k
.tran 10n 220u 0 10n
.meas tran peak max v(vin)
.meas tran later max v(vin) from=150u to=220u
.meas tran imax max i(Lcable)
.meas tran over6 INTEG par('u(v(vin)-6)') from=0 to=220u
.end
"""
    (WORK/'hot.cir').write_text(deck)
    p = subprocess.run(['ngspice','-b','hot.cir'],cwd=WORK,capture_output=True,text=True,check=True)
    results = {k:float(x) for k,x in re.findall(r'^(peak|later|imax|over6)\s+=\s+([-0-9.e+]+)',p.stdout,re.M)}
    if len(results)!=4:
        raise RuntimeError(p.stdout[-1000:]+p.stderr[-500:])
    return [results[k] for k in ('peak','later','imax')] + [results['over6']*1e6]


def main():
    WORK.mkdir(exist_ok=True,parents=True)
    REPORTS.mkdir(exist_ok=True,parents=True)
    rows=[]
    for values in product((.2,.7,1.4,2.),(.05,.15,.25),(2.5,4.,5.,6.),(.1,10.)):
        rows.append([*values,*case(*values)])
    with (REPORTS/'hotplug.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['L_uH','R_ohm','Ceff_uF','rise_us','raw_peak_V','raw_after149us_peak_V','cable_peak_A','raw_gt6V_us'])
        w.writerows(rows)
    worst=max(rows,key=lambda r:r[4])
    en_max=9.2*.505+5.e3*.1e-6
    en_min=4.75*.495-5.e3*.1e-6
    if en_max>=6 or en_min<=1.27:
        raise RuntimeError('EN operating range at nominal D1 clamp')
    print('Cold attach sensitivity only, J1 to raw VIN. Assumed 5.25 V, 10 mOhm capacitors.')
    print('Cable and source R, L, input rise and Ceff are independent hypothetical corners.')
    print('SMAJ5.0CA PWL 7.25 V knee and 9.2 V at 43.5 A. No TVS parasitic L or source limit.')
    print(len(rows),'cases. Raw VIN >6 V in', sum(r[4]>6. for r in rows), 'and >7 V in',sum(r[4]>7. for r in rows))
    print('Worst raw peak %.3f V at %.1f uH, %.2f ohm, %.1f uF, %.1f us rise' % (worst[4],*worst[:4]))
    print('Longest total time above 6 V %.3f us' % max(r[7] for r in rows))
    print('Max raw VIN from 149 us after step start to end of trace %.3f V' % max(r[5] for r in rows))
    print('TPS259531 IN absolute 20 V. EN %.3f V min at 4.75 V, %.3f V max at 9.2 V, 1%% R, 0.1 uA leakage.'%(en_min,en_max))
    print('SLVSE57C. EN rising max 1.27 V, recommended max 6 V. RILM 1.54k, plus 4.02k in parallel only for CC 3 A. No limiting model.')
    print('At 5 V and open dVdt, typical delay 149 us, 21.9 V/ms. 1.3 uF nominal output bank draws ~28.5 mA on this slope.')
    print('TPS70933 IN and TPS2553 inputs are on VSAFE. Absolute maxima 32 V and 7 V respectively. EN of U5 is open per TI §7.4.')
    print('No eFuse transfer model. 5.5 to 5.9 V clamp onset is not a guaranteed peak. Check VSAFE under hot replug and bounce.')
    print('BQ24392 remains on VIN, abs max 28 V, operating range 4.75 to 5.25 V. Verify detection after transient.')


if __name__ == '__main__':
    main()
