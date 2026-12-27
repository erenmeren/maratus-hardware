#!/usr/bin/env python3
"""DC screen of the assembled Dock. Read pads and filled copper with KiCad.
Use the *measured* series resistance of the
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
    'dock-base': [('VBUS_9V',['J1'],{'U11':1.85}), ('9V_SW',['U11'],{'U9':1.10,'U10':.75}), ('GND',['J1'],{'U9':1.10,'U10':.75}), ('5V_DOCK',['L1'],{'J3':1.70}),
                  ('GND',['U9'],{'J3':1.70}), ('5V_LED',['L2'],{'J3':1.21})],
    'dock-contact': [('PATH_A',['J1'],{'P1': .85}), ('PATH_B',['J1'],{'P1': .85}), ('GND',['J1'],{'P1': 1.70}),
                     ('5V_LED',['J1'],{'U2': 1.21}), ('LED_5V',['U2'],{'J2': 1.21}), ('GND',['J2'],{'J1': 1.21})],
}


def extract():
    data = {}
    for name, cases in CASES.items():
        dc.LAYERS = BASE if name == 'dock-base' else CONTACT
        board = ROOT / 'hardware' / name / f'maratus-{name}.kicad_pcb'
        data[name] = dc.extract(board, sorted({row[0] for row in cases}))
    DEST.parent.mkdir(exist_ok=True,parents=True)
    DEST.write_text(json.dumps(data))
    python = os.environ.get('SCIENCE_PYTHON') or (dc.SOLVER if dc.SOLVER.is_file() else sys.executable)
    subprocess.run([python, __file__, '--solve'],check=True)


def solve():
    data = json.loads(DEST.read_text())
    print('Dock plated copper only. Cu at 20 C, assumed 18 um barrel. Currents in A, shared equally by the pads of a part:')
    print('Core 1.70 over two wires, LEDs 1.21 (the highest limit of the switch U2). Convergence at 0.10/0.05 mm grid, finer result used.')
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
            drops[name,net,source[0]] = max(r['drop_mV'] for r in result['sinks'].values())
            print(name, net, 'from', source[0], 'max mV', *(round(x,3) for x in values),
                  'loss mW', round(result['loss_mW'],3))
    base, contact = CASES
    paths = [drops[contact,n,'J1']/.85/1000 for n in ('PATH_A','PATH_B')]
    copper = (drops[base,'5V_DOCK','L1'] + drops[base,'GND','U9'] + drops[contact,'GND','J1'])/1.70/1000
    low, typ, high = limits.output_range()
    trip = limits.light_limit()
    print(f'Copper in mOhm: U9 to the contacts and back {1000*copper:.2f}, contact board per 5 V wire', *(round(1000*p,2) for p in paths))
    print(f'Converter outputs {low:.3f}..{typ:.3f}..{high:.3f} V. Added: 50 mOhm return harness, 100 mOhm Core U6, 25 mOhm Core copper.')
    print('Cable and contact resistance in mOhm per 5 V wire; "open" = that wire or pin is broken.')
    print(f'Always at once: radio, PHY, screen 100 %, sound at its peak. LEDs: {limits.LIGHT:.2f} A on average, or {trip[1]:.2f} A, where U2 limits at the latest.')
    print(f'Charger 9 V -5 % ({limits.PD_VOLTS[0]} V), cable and contacts {limits.CABLE*1000:.0f} mOhm; converter efficiency {limits.CONVERTER_EFF:.2f} assumed.')
    print(f'Input switch U11 {limits.SWITCH_R*1000:.0f} mOhm (hot, tps25947.pdf p.9).')
    print('eff Vout  R_A  R_B   LEDs   I_A   I_B    Vsys    Core    J1 V   9V_SW  charger A')
    errors, rows, most = [], 0, 0.
    spare = dict(wire=9., core=9., converter=9., light=9., charger=9., fault=9., switch=9.)
    lowest, highest, j1, behind = 9., 0., 9., 9.
    for eff in (.85, .9):
        for vout in (low, typ, high):
            for wire_a,wire_b in [(50,50),(50,150),(150,50),(50,500),(150,None)]:
                ra, rb = paths[0]+wire_a/1000, 1e6 if wire_b is None else paths[1]+wire_b/1000
                resistance = copper+.050+.125+ra*rb/(ra+rb)
                i = 1.
                for _ in range(40):
                    vsys = vout-i*resistance
                    i = limits.load(vsys,eff,1.,1)
                ia,ib = i*rb/(ra+rb), i*ra/(ra+rb)
                for leds in (0., limits.LIGHT, trip[1]):
                    i9, at, sw = limits.input_amps(vout*(i+leds)/limits.CONVERTER_EFF, limits.PD_VOLTS[0])
                    margin = dict(wire=limits.WIRE_LIMIT-max(ia,ib), core=limits.CORE_LIMIT-i, converter=limits.CONVERTER_LIMIT-i,
                                  light=trip[0]-limits.LIGHT, switch=limits.switch_limit()[0]-i9)
                    margin['fault' if leds == trip[1] else 'charger'] = limits.PD_AMPS-i9
                    spare = {k:min(spare[k],margin.get(k,9.)) for k in spare}
                    lowest, highest, j1, behind = min(lowest,vsys), max(highest,vout), min(j1,at), min(behind,sw)
                    if min(v for k,v in margin.items() if k != 'fault') <= 0:
                        errors.append((leds,vout,eff,margin))
                    if leds <= limits.LIGHT:
                        most = max(most,vout*(i+leds))
                    rows += 1
                    print(f'{eff:.2f} {vout:.3f} {wire_a:4} {wire_b or "open":>4}  {leds:.2f}  {ia:.3f} {ib:.3f}  {vsys:.3f}   {i:.3f}   {at:.3f}   {sw:.3f}   {i9:.3f}')
    if errors:
        raise ValueError(errors)
    print('Smallest margins (mA): one wire {wire:.0f}, Core input {core:.0f}, Core converter {converter:.0f}, light switch above 1 A {light:.0f}, '
          'charger at 2 A {charger:.0f}; LEDs held at the highest limit {fault:.0f}, input switch {switch:.0f}'.format(**{k:1000*v for k,v in spare.items()}),
          f'. Lowest 5V_SYS {lowest:.3f} V, lowest J1 {j1:.3f} V, behind U11 {behind:.3f} V.')
    volts = limits.PD_VOLTS[0]-limits.PD_AMPS*(limits.CABLE+limits.SWITCH_R)
    print(f'The charger margin holds for {limits.CONVERTER_EFF:.0%} efficiency of U9 and U10. At {most/(volts*limits.PD_AMPS):.1%} the 2 A are used up. Measure the efficiency.')
    if lowest < 4.3 or highest > 5.5 or behind < limits.enable_range(True)[2] or j1 < limits.switch_window('on')[2]:
        raise ValueError(('outside REVD_START_MV..REVD_MAX_MV or below an enable',lowest,highest,j1,behind))
    print(f'PASS {rows} static scenarios, everything at full level at once, a broken wire included. Measure the charger current and the peaks.')


if __name__ == '__main__':
    solve() if '--solve' in sys.argv else extract()
