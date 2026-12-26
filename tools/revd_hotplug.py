#!/usr/bin/env python3
"""Cold attach to a live USB-C cable. Sensitivity model.

D1 uses the breakdown and clamp data of Vishay's SMAJ10CA with a piecewise linear knee. Parasitic L, TVS delay, source
foldback and contact bounce are not modelled. A PD source gives 5 V at attach; 9.45 V stands for a contact that bounces
under a source that has not yet fallen back.
"""
from itertools import product
from pathlib import Path
import csv
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'out/revd/hotplug'
REPORTS = ROOT / 'reports/rev-e'


def case(volts, l_uh, r_ohm, c_uf, rise_us):
    deck = f"""Dock J1, input of the converter, converter off
V1 src 0 PWL(0 0 1u 0 {1+rise_us}u {volts})
Rcable src a {r_ohm}
Lcable a vin {l_uh}u
Resr vin cap 0.010
Cin cap 0 {c_uf}u
Bclamp vin 0 I=max(0,(v(vin)-12.3)*23.5/4.7)
Ren vin 0 111.8k
.tran 10n 220u 0 10n
.meas tran peak max v(vin)
.meas tran later max v(vin) from=150u to=220u
.meas tran imax max i(Lcable)
.meas tran over16 INTEG par('u(v(vin)-16)') from=0 to=220u
.end
"""
    (WORK/'hot.cir').write_text(deck)
    p = subprocess.run(['ngspice','-b','hot.cir'],cwd=WORK,capture_output=True,text=True,check=True)
    results = {k:float(x) for k,x in re.findall(r'^(peak|later|imax|over16)\s+=\s+([-0-9.e+]+)',p.stdout,re.M)}
    if len(results)!=4:
        raise RuntimeError(p.stdout[-1000:]+p.stderr[-500:])
    return [results[k] for k in ('peak','later','imax')] + [results['over16']*1e6]


def main():
    WORK.mkdir(exist_ok=True,parents=True)
    REPORTS.mkdir(exist_ok=True,parents=True)
    rows=[]
    for values in product((5.25,9.45),(.2,.7,2.),(.05,.15,.25),(6.,12.,24.),(.1,10.)):
        rows.append([*values,*case(*values)])
    with (REPORTS/'hotplug.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['source_V','L_uH','R_ohm','Ceff_uF','rise_us','raw_peak_V','raw_after149us_peak_V','cable_peak_A','raw_gt16V_us'])
        w.writerows(rows)
    worst=max(rows,key=lambda r:r[5])
    print('Cold attach sensitivity only, J1 to the converter input. Assumed 5.25 V (attach) and 9.45 V (bounce), 10 mOhm capacitors.')
    print('Cable and source R, L, input rise and Ceff are independent hypothetical corners.')
    print('SMAJ10CA PWL 12.3 V knee and 17.0 V at 23.5 A (smaj5.0a_vishay.pdf p.2). No TVS parasitic L or source limit.')
    print('Worst peak %.3f V at %.2f V source, %.1f uH, %.2f ohm, %.1f uF, %.1f us rise' % (worst[5],*worst[:5]))
    for v in (5.25,9.45):
        print('%.2f V source: highest peak %.3f V, highest cable current %.1f A' % (v,max(r[5] for r in rows if r[0]==v),max(r[7] for r in rows if r[0]==v)))
    print('U9, U10: 32 V absolute, 30 V recommended (tps62933.pdf p.5); input capacitors 25 V, 100 nF 50 V.')
    if worst[5]>=25:
        raise RuntimeError('converter input above its rating')
    print(f'PASS {len(rows)} cases below 25 V, the rating of the input capacitors. Check J1 under hot replug and bounce with a scope.')

if __name__ == '__main__':
    main()
