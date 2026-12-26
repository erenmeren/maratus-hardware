#!/usr/bin/env python3
"""Cold attach to a live USB-C cable, and a dead short behind the input switch. Sensitivity model.

At attach the input switch U11 is closed: only C117 and C131 stand at J1. D1 uses the breakdown and clamp data of Vishay's
SMAJ22CA with a piecewise linear knee; the BOM's part is MDD's SMAJ22CA (C113961), with the same catalogue figures. Parasitic L, TVS delay, source foldback and contact bounce are not modelled. A PD
source gives 5 V at attach; 9.45 V stands for a contact that bounces under a source that has not yet fallen back.
"""
from itertools import product
from pathlib import Path
import csv
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'out/revd/hotplug'
REPORTS = ROOT / 'reports/rev-e'


def run(deck, names):
    (WORK/'hot.cir').write_text(deck)
    p = subprocess.run(['ngspice','-b','hot.cir'],cwd=WORK,capture_output=True,text=True,check=True)
    results = {k:float(x) for k,x in re.findall(r'^(\w+)\s+=\s+([-0-9.e+]+)',p.stdout,re.M) if k in names}
    if len(results)!=len(names):
        raise RuntimeError(p.stdout[-1000:]+p.stderr[-500:])
    return [results[k] for k in names]


def case(volts, l_uh, r_ohm, c_uf, rise_us):
    *volt, over = run(f"""Dock J1 at attach, the input switch closed
V1 src 0 PWL(0 0 1u 0 {1+rise_us}u {volts})
Rcable src a {r_ohm}
Lcable a vin {l_uh}u
Resr vin cap 0.010
Cin cap 0 {c_uf}u
Bclamp vin 0 I=max(0,(v(vin)-26.9)*11.3/8.6)
Ren vin 0 482k
.tran 10n 220u 0 10n
.meas tran peak max v(vin)
.meas tran later max v(vin) from=150u to=220u
.meas tran imax max i(Lcable)
.meas tran over20 INTEG par('u(v(vin)-20)') from=0 to=220u
.end
""", ('peak','later','imax','over20'))
    return volt+[over*1e6]


def short(l_uh, r_ohm, c_uf):
    """A dead short behind U11, 9.45 V: its fast trip opens 0.5 us after 5.6 A (tps25947.pdf p.10, p.11); the cable's coil then lifts J1."""
    return run(f"""short behind the switch
V1 src 0 9.45
Rcable src a {r_ohm}
Lcable a vin {l_uh}u
Resr vin cap 0.010
Cin cap 0 {c_uf}u
Bclamp vin 0 I=max(0,(v(vin)-26.9)*11.3/8.6)
S1 vin 0 gate 0 sw
.model sw sw(vt=0.5 ron=0.045 roff=1meg)
Vg gate 0 PWL(0 0 1u 0 1.01u 1 1.6u 1 1.7u 0)
.tran 5n 60u 0 5n
.meas tran peak max v(vin)
.meas tran imax max i(Lcable)
.end
""", ('peak','imax'))


def main():
    WORK.mkdir(exist_ok=True,parents=True)
    REPORTS.mkdir(exist_ok=True,parents=True)
    rows=[]
    for values in product((5.25,9.45),(.2,.7,2.),(.05,.15,.25),(.6,1.2,2.4),(.1,10.)):
        rows.append([*values,*case(*values)])
    with (REPORTS/'hotplug.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['source_V','L_uH','R_ohm','Ceff_uF','rise_us','raw_peak_V','raw_after149us_peak_V','cable_peak_A','raw_gt20V_us'])
        w.writerows(rows)
    worst=max(rows,key=lambda r:r[5])
    print('Cold attach sensitivity only, at J1 with U11 closed (C117, C131). Assumed 5.25 V (attach) and 9.45 V (bounce), 10 mOhm capacitors.')
    print('Cable and source R, L, input rise and Ceff are independent hypothetical corners.')
    print('SMAJ22CA PWL 26.9 V knee and 35.5 V at 11.3 A (smaj5.0a_vishay.pdf p.2): it carries nothing here. No TVS parasitic L or source limit.')
    print('Worst peak %.3f V at %.2f V source, %.1f uH, %.2f ohm, %.1f uF, %.1f us rise' % (worst[5],*worst[:5]))
    for v in (5.25,9.45):
        print('%.2f V source: highest peak %.3f V, highest cable current %.1f A' % (v,max(r[5] for r in rows if r[0]==v),max(r[7] for r in rows if r[0]==v)))
    trips = [(*v,*short(*v)) for v in product((.2,.7,2.),(.05,.15),(.6,1.2,2.4))]
    top = max(trips,key=lambda r:r[3])
    print('Dead short behind U11 at 9.45 V: J1 peaks at %.3f V with %.1f uH, %.2f ohm, %.1f uF; at most %.1f A in the cable.' % (top[3],*top[:3],max(r[4] for r in trips)))
    print('U11 28 V absolute, 23 V recommended (tps25947.pdf p.7, p.8), U8 30 V, C117 25 V. The converters behind U11 see its ramp.')
    if worst[5]>=23 or top[3]>=25:
        raise RuntimeError('input above a rating')
    print(f'PASS {len(rows)} attach cases below 23 V, {len(trips)} shorts (a fault, once) below the 25 V of C117. Check J1 under hot replug and bounce with a scope.')

if __name__ == '__main__':
    main()
