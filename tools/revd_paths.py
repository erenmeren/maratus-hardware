#!/usr/bin/env python3
"""DC screen of the assembled Dock. Read pads and filled copper with KiCad.
Each leg is solved at 0.55 A. Use the *measured* series resistance of the
complete cable and both spring paths to replace the illustrative cases.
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
CONTACT = {'F.Cu': (.035,.0175), 'B.Cu': (.035,1.1825)}
GROUNDS = ['P101','P104','P107','P110','P203','P208','P210']
CASES = {
    'dock-base': [('VIN',['J1'],{'U6':1.1}), ('VSAFE',['U6'],{'U2': .55,'U3': .55}), ('GND',['J1'],{'J3': 1.10}),
                  ('PATH_A',['U2'],{'J3': .55}), ('PATH_B',['U3'],{'J3': .55})],
    'dock-contact': [('PATH_A',['J1'],{'P201': .55}), ('PATH_B',['J1'],{'P202': .55}),
                     ('GND',['J1'],dict.fromkeys(GROUNDS,1.10/len(GROUNDS)))],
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
    print('Board net convergence at 0.10/0.05 mm grid, finer result used for the load model.')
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
    for channel, chip, spring in [('PATH_A','U2','P201'),('PATH_B','U3','P202')]:
        paths.append((drops[base,'VSAFE'][chip]['drop_mV'] + drops[base,channel]['J3']['drop_mV']
                     + drops[contact,channel][spring]['drop_mV'])/.55/1000)
    common = drops[base,'VIN']['U6']['drop_mV']/1100
    ground=(drops[base,'GND']['J3']['drop_mV']+
            max(p['drop_mV'] for p in drops[contact,'GND'].values()))/1.10/1000
    print('Copper equivalent at balanced load, J1 to U6 common, protected copper as a drop per leg (mOhm)')
    print('VBUS, A, B and common ground', *(round(1000*r,2) for r in [common,*paths,ground]))
    print('Static scenarios. Vdock measured at J1. Added 135 mOhm per TPS2553, 50 mOhm return harness,')
    print('53 mOhm Dock eFuse, 100 mOhm Core U6 and 25 mOhm Core copper. Harness/contact resistance in mOhm per positive leg.')
    print('Full = 100% plus tone, normal = 100%, beep = 40% plus tone, weak = 80%, lowtone = 20% plus tone.')
    print(f'glow = 50% plus the light line at {limits.LIGHT*1000:.0f} mA, glowtone = 10% plus tone and the light line at {limits.LIGHT_BEEP*1000:.0f} mA.')
    print('Radio transmitting, PHY powered, V_ACC off but for glow. PWM proportional power assumed. Current includes logic.')
    print('Compare 1.5 A and 3 A eFuse sensitivity minima and individual leg IOSmin. No current limit dynamics.')
    print('The 500 mOhm fault and simultaneous maximum stress are diagnostic cases.')
    limit = limits.spring_limits()[0]
    imin, imax = [limits.source_limits(boost)[0] for boost in (False,True)]
    print('eff Vdock  R_A R_B   mode       I_A   I_B    Vsys    load   1.5A    3A')
    errors = []
    spare = 1.
    for eff in (.85, .9):
        for va in (4.75,5.,5.25):
            for wire_a,wire_b in [(50,50),(50,150),(150,50),(50,500)]:
                ra=paths[0]+.135+wire_a/1000
                rb=paths[1]+.135+wire_b/1000
                upstream=common+ground+.053+.050
                resistance=upstream+.125+ra*rb/(ra+rb)
                for mode,bl,tone,light in [('full',1,True,0),('normal',1,False,0),('beep',.40,True,0),
                                    ('weak',.80,False,0),('lowtone',.20,True,0),
                                    ('glow',.50,False,limits.LIGHT),('glowtone',.10,True,limits.LIGHT_BEEP)]:
                    i=1.
                    for _ in range(20):
                        vsys=va-i*resistance-limits.QUIESCENT*upstream
                        i=limits.load(vsys,eff,bl,tone,light)
                    ia,ib=i*rb/(ra+rb),i*ra/(ra+rb)
                    total=i+limits.QUIESCENT
                    def risk(threshold):
                        if max(ia,ib)>=limit:
                            return 'SHARE'
                        return 'TOTAL' if total>=threshold else 'below'
                    expected=(max(wire_a,wire_b)<=150 and (mode in ('weak','lowtone','glow','glowtone') or
                              (mode in ('normal','beep') and va>=5)))
                    if (expected and risk(imin)!='below') or (max(wire_a,wire_b)<=150 and risk(imax)!='below'):
                        errors.append((mode,va,eff,total))
                    print(f'{eff:.2f} {va:5.2f}  {wire_a:3} {wire_b:3}   {mode:8} {ia:.3f} {ib:.3f}  {vsys:.3f}   {total:.3f}    {risk(imin):6}  {risk(imax)}')
                    if mode in ('glow','glowtone') and max(wire_a,wire_b)<=150:
                        spare=min(spare,imin-total)
    if errors:
        raise ValueError(errors)
    if spare<.05:
        raise ValueError(('light line margin',spare))
    print(f'Light line, average current: at least {1000*spare:.0f} mA below the lowest 1.5 A estimate. LED pulses are higher, measure them.')
    print('PASS 168 static scenarios, qualified combinations below estimated thresholds. Check 500 mOhm rows separately.')


if __name__ == '__main__':
    solve() if '--solve' in sys.argv else extract()
