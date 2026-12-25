#!/usr/bin/env python3
"""DC screen of the assembled Dock. Read pads and filled copper with KiCad.
Each leg is solved at 0.55 A. Use the *measured* series resistance of the
complete cable and both socket contacts to replace the illustrative cases.
"""
import json
from pathlib import Path
import os
import subprocess
import sys
import check_power as dc
import revd_limits as limits

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'out/revd/paths.json'
# (Cu thickness, centre depth) in mm. Contact uses nominal outer 1 oz.
BASE = {'F.Cu': (.035,.0175), 'In1.Cu': (.0152,.1420),
        'In2.Cu': (.0152,1.4222), 'B.Cu': (.035,1.5467)}
CONTACT = {'F.Cu': (.035,.0175), 'B.Cu': (.035,1.5825)}
CASES = {
    'dock-base': [('VIN',['J1'],{'U6':1.1}), ('VSAFE',['U6'],{'U2': .55,'U3': .55}), ('GND',['J1'],{'J3': 1.10}),
                  ('PATH_A',['U2'],{'J3': .55}), ('PATH_B',['U3'],{'J3': .55})],
    'dock-contact': [('PATH_A',['J1'],{'P1': .55}), ('PATH_B',['J1'],{'P1': .55}),
                     ('GND',['J1'],{'P1': 1.10}), ('V_ACC',['P1'],{'J2': .638})],
}


def extract():
    data = {}
    for name, cases in CASES.items():
        dc.LAYERS = BASE if name == 'dock-base' else CONTACT
        board = ROOT / 'hardware' / name / f'maratus-{name}.kicad_pcb'
        data[name] = dc.extract(board, [row[0] for row in cases])
    DEST.parent.mkdir(exist_ok=True,parents=True)
    DEST.write_text(json.dumps(data))
    python = os.environ.get('SCIENCE_PYTHON') or (dc.SOLVER if dc.SOLVER.is_file() else sys.executable)
    subprocess.run([python, __file__, '--solve'],check=True)


def solve():
    data = json.loads(DEST.read_text())
    print('Dock plated copper only. Cu at 20 C, assumed 18 um barrel. 1.10 A, equally divided.')
    print('V_ACC: the light line at the highest limit of the Core\'s U9, 0.638 A. Board net convergence at 0.10/0.05 mm grid, finer result used for the load model.')
    drops = {}
    for name, cases in CASES.items():
        dc.LAYERS = BASE if name == 'dock-base' else CONTACT
        for net, source, sinks in cases:
            values = []
            for h in (.1,.05):
                result = dc.solve(data[name][net],source,sinks,h=h)
                if result.get('error') or result['open'] or set(result['sinks']) != set(sinks):
                    raise ValueError((name,net,result))
                values.append(max(r['drop_mV'] for r in result['sinks'].values()))
            drops[name,net] = result['sinks']
            print(name, net, 'max mV', *(round(x,3) for x in values),
                  'loss mW', round(result['loss_mW'],3))
    base, contact = CASES
    paths=[]
    for channel, chip, pin in [('PATH_A','U2','P1'),('PATH_B','U3','P1')]:
        paths.append((drops[base,'VSAFE'][chip]['drop_mV'] + drops[base,channel]['J3']['drop_mV']
                     + drops[contact,channel][pin]['drop_mV'])/.55/1000)
    common = drops[base,'VIN']['U6']['drop_mV']/1100
    ground=(drops[base,'GND']['J3']['drop_mV']+
            max(p['drop_mV'] for p in drops[contact,'GND'].values()))/1.10/1000
    print('Copper equivalent at balanced load, J1 to U6 common, protected copper as a drop per leg (mOhm)')
    print('VBUS, A, B and common ground', *(round(1000*r,2) for r in [common,*paths,ground]))
    print('Static scenarios. Vdock measured at J1. Added 135 mOhm per TPS2553, 50 mOhm return harness,')
    print('53 mOhm Dock eFuse, 100 mOhm Core U6 and 25 mOhm Core copper. Harness/contact resistance in mOhm per positive leg.')
    print(f'Only a 3 A source switches the paths on. full = 100 % and sound at its peak, all = the same and the light line at')
    print(f'{limits.LIGHT*1000:.0f} mA, light = 100 % and the light line, screen = 100 %. Radio transmitting, PHY powered, PWM proportional power assumed.')
    print('Compared with the lowest eFuse estimate for 3 A, the lowest limit of one path and of the Core input. No limit dynamics.')
    print('The 500 mOhm fault rows are diagnostic cases.')
    limit = limits.spring_limits()[0]
    imin = limits.source_limits(True)[0]
    print('eff Vdock  R_A R_B   mode       I_A   I_B    Vsys    load   result')
    errors, rows = [], 0
    spare = dict(fuse=9., path=9., core=9.)
    lowest = 9.
    for eff in (.85, .9):
        for va in (4.75,5.,5.25):
            for wire_a,wire_b in [(50,50),(50,150),(150,50),(50,500)]:
                ra=paths[0]+.135+wire_a/1000
                rb=paths[1]+.135+wire_b/1000
                upstream=common+ground+.053+.050
                resistance=upstream+.125+ra*rb/(ra+rb)
                for mode,tone,light in [('screen',0,0),('full',1,0),('light',0,limits.LIGHT),('all',1,limits.LIGHT)]:
                    i=1.
                    for _ in range(40):
                        vsys=va-i*resistance-limits.QUIESCENT*upstream
                        i=limits.load(vsys,eff,1.,tone,light)
                    ia,ib=i*rb/(ra+rb),i*ra/(ra+rb)
                    margin=dict(fuse=imin-i-limits.QUIESCENT, path=limit-max(ia,ib), core=limits.CORE_LIMIT-i)
                    ok=min(margin.values())>0
                    if max(wire_a,wire_b)<=150:
                        spare={k:min(spare[k],margin[k]) for k in spare}
                        lowest=min(lowest,vsys)
                        if not ok:
                            errors.append((mode,va,eff,margin))
                    rows+=1
                    print(f'{eff:.2f} {va:5.2f}  {wire_a:3} {wire_b:3}   {mode:8} {ia:.3f} {ib:.3f}  {vsys:.3f}   {i:.3f}    {"below" if ok else "LIMIT"}')
    if errors:
        raise ValueError(errors)
    print('Smallest margins (mA): eFuse {fuse:.0f}, one path {path:.0f}, Core input {core:.0f}'.format(**{k:1000*v for k,v in spare.items()}),
          f'; lowest 5V_SYS {lowest:.3f} V.')
    if lowest<3.9:
        raise ValueError(('below REVD_STOP_MV',lowest))
    print(f'PASS {rows} static scenarios, all but the 500 mOhm rows below every limit without dimming. Measure LED pulses and sound peaks.')


if __name__ == '__main__':
    solve() if '--solve' in sys.argv else extract()
