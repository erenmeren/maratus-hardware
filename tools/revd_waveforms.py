#!/usr/bin/env python3
"""Secondary corner screen of stored ngspice windows, never a physical test."""
import csv
from pathlib import Path
import re
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/'reports/rev-d'


def run():
    with (REPORT/'assembly.csv').open() as f:
        components = {r['ref']: r['value'] for r in csv.DictReader(f)
                      if r['board']=='core' and r['fit']!='DNP'}
    if (components['R201'],components['R202']) != ('499k 1%','499k 1%'):
        raise ValueError('Re-evaluate HP feedback ratio')
    # TPS62130 report includes FB leakage. TLV62569 section 6.5 has no
    # corresponding limit for bias. No P4 FB_DCDC action is modelled here.
    m = re.search(r'U13 PSM spec, C=22uF\s+([0-9.]+)\.\.([0-9.]+) V',(REPORT/'power.txt').read_text())
    lo33, hi33 = map(float,m.groups())
    limits = {'3V3':(lo33,hi33,3.,3.6,2.01,1.56,'U2'),
              'VDD_HP':(.588*(1+.99/1.01),.612*(1+1.01/.99),.99,1.30,1.,1.,'U1')}
    drops = (REPORT/'copper.txt').read_text()

    def drop(net, ref):
        return float(re.search(rf' {net} drop at {ref}: ([0-9.]+) mV',drops)[1])*.001

    print('Raw 10 ns samples in the stored load windows. ESP32-P4 Table 5-2 and C5 module rated ranges.')
    print('Combine independent DC limits, switching excursion and nominal Cu+GND loss for sensitivity only.')
    print('3V3 excursion factors 2.01 down and 1.56 up round the simulated vs TI graph ratios upward.')
    print('HP uses unscaled excursions. TLV62569 model adapted for ngspice. No P4 active trim or FB leakage.')
    expected = {'A1':'3V3','A3':'3V3','A4':'3V3','B1':'VDD_HP','B2':'VDD_HP','B3':'VDD_HP'}
    with np.load(ROOT/'out/spice/plot.npz',allow_pickle=False) as data:
        for key in data.files:
            name, rail, shift, _ = key.split('|',3)
            if rail not in limits:
                continue
            if expected.pop(name)!=rail:
                raise ValueError(key)
            t, v = data[key]
            t = t-float(shift)
            if (not np.isfinite(v).all() or not np.isfinite(t).all() or
                    not (np.diff(t)>0).all() or t[-1]<2.959e-3):
                raise ValueError(f'Invalid trace {key}')
            v0,v1,low,high,k0,k1,ref=limits[rail]
            low_samples=[]
            high_samples=[]
            for mark,end in [(2.,2.06),(2.6,2.96)]:
                # Reference each window to 8 us at its own pre-step load.
                base = v[(t >= (mark-.009)*.001) & (t<(mark-.001)*.001)]
                event = v[(t>=mark*.001)&(t<end*.001)]
                if len(base)<795 or len(event)<5995:
                    raise ValueError(f'Missing samples for {name}')
                low_samples.append(base.mean()-event.min())
                high_samples.append(event.max()-base.mean())
            cu = drop(rail,ref)+drop('GND',ref)
            vmin, vmax = v0-k0*max(low_samples)-cu, v1+k1*max(high_samples)
            if vmin<low or vmax>high:
                raise ValueError((name,vmin,vmax))
            print(f'PASS {name} {rail} at {ref}, DC {v0:.4f}..{v1:.4f} V, assumed drop {cu*1e3:.1f} mV, '
                  f'combined {vmin:.4f}..{vmax:.4f} V vs {low:.2f}..{high:.2f} V')
    if expected:
        raise ValueError(f'Missing cases {expected}')
    print('No claim outside the saved windows or for assembly tolerance, ageing, temperature or reset timing.')


if __name__=='__main__':
    run()
