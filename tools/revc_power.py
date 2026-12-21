#!/usr/bin/env python3
"""Rev C component tolerance and load scenarios. Sources and assumptions in reports/rev-c/README.md.
Run after verify_revc.py. This is an analytical screen, not vendor switch models or a thermal field solution.
"""
from itertools import product
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/revc/power'


def divider(label, upper, lower, lo, hi, nanoamps, tol=.001):
    # Iin positive into the IC. Independent endpoints for both resistors and the input.
    v = [ref*(1+rt/rb)+sign*nanoamps*1e-9*rt
         for ref, rt, rb, sign in product([lo,hi], [(1-tol)*upper,(1+tol)*upper],
                                           [(1-tol)*lower,(1+tol)*lower], [-1,1])]
    print(f'{label}  {min(v):.4f}..{max(v):.4f} V')
    return min(v), max(v)


def corners():
    print('Static corners at initial resistor tolerance, unspecified effects omitted')
    divider('U6 OVP rising ', 22600,4990,1.01,1.10,100)
    divider('U6 OVP falling', 22600,4990,.99,1.09,100)
    divider('U15 isolate release',31600,3400,.396,.404,15)
    divider('U15 disconnect     ',31600,3400,.387,.400,15)
    divider('U13 PWM, Vin >= Vo+1V',31600,10100,.7856,.8144,100)
    low, high = divider('U13 PSM spec, C=22uF ',31600,10100,.7816,.8224,100)
    divider('U13 PSM sensitivity incl assumed 25ppm/K x 65K per resistor',31600,10100,
            .7816,.8224,100,.001+25e-6*65)
    print(f'U10/U16 falling {2.93*.98:.4f}..{2.93*1.02:.4f} V, max release {2.93*1.02*1.015:.4f} V')
    # The status output is open drain. With IN1 active R116 and R126 act in series.
    for mode in ['IN2 -> IN1', 'IN1 -> IN2']:
        def trigger(v,r107,r108,r110,r125,r126,r116,offset):
            target=v*r110/(r110+r125)+offset
            st, resistance=(0.,r126) if mode.startswith('IN2') else (v,r126+r116)
            return target+r107*(target/r108+(target-st)/resistance)
        nominal=[8060,4990,4990,5100,39200,10000]
        results=[trigger(v,*rs,offset) for v,*rs,offset in product(
            [low,high],*[(r*.99,r*1.01) for r in nominal],[-.04,.04])]
        print(f'U6 {mode} nominal {trigger(3.3,*nominal,0):.3f} V, '
              f'ideal ST, assumed ±40mV comparison {min(results):.3f}..{max(results):.3f} V')
    print(f'R409 initial nominal at 100% duty {204/5.62:.2f} mA. Previous 5.1 ohm would allow {220/(5.1*.99):.2f} mA.')
    print(f'Stress at +60 K and -200ppm/K TCR, ignoring other errors {220/(5.62*.99*.988):.2f} mA. Measure at temperature.')
    if 220/(5.62*.99)+.0025 >= 40:
        raise ValueError('R409 initial tolerance')
    print(f'LED current at full duty {188/(5.62*1.01):.2f}..{220/(5.62*.99):.2f} mA (TA >= 25 C)')
    print(f'Panel nominal LED power {18.6*.04:.3f} W, assumed 85% efficiency: {18.6*.04/.85/3.3:.3f} A at 3V3')


    return low


def thermal():
    print('Thermal sensitivity, loss (W) and rise (K), separate JEDEC boards, no mutual heating')
    for device, theta, resistance, currents in [
            ('U6 TPS2121',72.5,.1,[1.,1.8,2.]),
            ('Dock U6 TPS259531',65.6,.053,[1.,1.2,1.475]),
            ('Dock U2 or U3 TPS2553',182.6,.135,[.555,.6,.738])]:
        for i in currents:
            loss = i*i*resistance
            print(f'{device} {i:g} A ohmic {loss:.3f} W  +{theta*loss:.1f} K')
    for device, theta, pout in [('U13 3V3 @2A',45,3.3*2),('U8 BL @40mA',263.8,18.6*.040)]:
        for eff in [.85,.90,.95]:
            loss = pout*(1/eff-1)
            print(f'{device} {eff:.0%} efficiency scenario {loss:.3f} W  +{theta*loss:.1f} K')
    print('Power-path example: 5V at dock, 150mOhm common loss incl cables/return & PCB,')
    print('50mOhm per harness/contact plus TPS2553 switches, Dock U6 53mOhm, Core U6 100mOhm.')
    for load in [1.,1.11,1.2]:
        vin=5-load*(.15+.053+(.135+.05)/2)
        print(f'{load:g} A  VIN {vin:.3f} V  5V_SYS {vin-load*.1:.3f} V, '
              f'I3V3 if 90% efficient and no direct loads {load*(vin-load*.1)*.90/3.3:.3f} A')


def dock():
    # TPS2553 DBV SLVS841G, equations 1-3 with the resistor tolerance outside the curve.
    low, typ, high = (k / (39.2*f)**e / 1000 for k, f, e in
                      [(25230, 1.01, 1.016), (23950, 1, .977), (22980, .99, .94)])
    print('Dock USB-C 1.5 / 3 A. TPS2553 IOS curve per path (A)', *(round(x, 5) for x in (low,typ,high)))
    logic = .005   # assumed allocation. Verify with a slow VBUS ramp and at both temperature limits.
    print(f'Combined limit {2*low:.4f}..{2*high:.4f} A, plus {logic*1000:g} mA housekeeping budget. '
          f'Headroom to 1.5 A {1000*(1.5-2*high-logic):.2f} mA.')
    if 2*high+logic >= 1.5 or not (855 <= 899*.99 < 899*1.01 <= 920):
        raise ValueError('Source current or TUSB320 VBUS_DET bound')
    # Conservative load budget. Include the active PHY and flash, not just the processor and radio.
    print('3V3 stress allocation in A. Measured system load is unknown.')
    loads = {'P4 incl HP input': .430, 'C5 TX': .403, 'PHY': .060, 'BL': .310,
             'panel': .030, '1V8': .005, 'flash/other': .050}
    print(loads, 'total', round(sum(loads.values()), 3))
    print('5V_SYS required A at 90% buck efficiency, 150 mA buzzer, V_ACC off')
    for v in (4.1,4.4,4.6,4.8,5.0):
        need = 3.3*sum(loads.values())/(.9*v)+.150
        print(f'{v:.2f} V  {need:.4f} A  margin to combined min {(2*low-need)*1e3:+.1f} mA')
    print('At 1.11 A example only, without current limiting, largest share allowed at IOSmin '
          f'{low/1.11:.1%}. One contact cannot carry the full assumed load.')
    print('Independent steady-state limit curves omit inrush, transient overshoot, overload and fault recovery.')
    for source,cc,allowed_n,high_det,expected in [
        ('unattached',0,1,0,0),('Type-C default / SDP',0,0,0,0),('open D+/D-',0,0,0,0),
        ('Type-C 1.5 A',1,1,0,1),('Type-C 3 A',1,0,0,1),('DCP / CDP',0,0,1,1),
        ('Apple / TomTom pattern, validate rated current separately',0,0,1,1),
        ('permission absent',0,1,1,0)]:
        # Ideal stable output states from SLLSEQ8D Table 3 and SLIS146G Tables 1 and 2.
        enabled = cc or (not allowed_n and high_det)
        if bool(enabled) != bool(expected):
            raise ValueError(source)
        print(f"{'ON ' if enabled else 'OFF'} {source}")


def radio(vstart):
    """Incremental C5 pulse. Buck response approximated by delayed current, not a guessed control loop.
    Check the exact charge deficit at the end of a flat step against an independent transient solve.
    """
    import csv
    step = .403
    reset = 2.93 * 1.02
    print('3V3 radio sensitivity. ΔI=403 mA hypothetical rectangular deficit. TI models are in buck.txt.')
    print('Effective µF  ESR mΩ  delay µs  Vmin  mV above reset / ESP / PHY at worst initial PSM voltage')
    rows = []
    for c,esr,dt in product([33,50,66], [.010,.025,.050], [2,5,10,15,20]):
        circuit = f"""Incremental deficit, no replenishment during the delay
Crail cap 0 {c}u ic={vstart}
Resr cap rail {esr}
Istep rail 0 pulse(0 {step} 1u 1n 1n {dt}u 100u)
.tran 5n 23u 0 5n uic
.meas tran vmin MIN v(rail) FROM=0.9u TO=22u
.end
"""
        path = OUT / f'radio_{c}_{round(esr*1000)}_{dt}.cir'
        path.write_text(circuit)
        result = subprocess.run(['ngspice','-b',str(path)], check=True, capture_output=True, text=True)
        minimum = float(re.search(r'vmin\s*=\s*([0-9.eE+-]+)', result.stdout)[1])
        if abs(minimum - (vstart-step*(esr+dt/c))) > .0002:
            raise ValueError(path)
        margins = [round((minimum-x)*1000,2) for x in [reset,3.,3.135]]
        rows.append([c, round(esr*1000),dt,round(vstart,6),minimum,*margins])
        if esr == .025:
            print(f'{c:12} {esr*1e3:7.0f} {dt:9} {minimum:7.4f}', *margins)
    with (ROOT/'reports/rev-c/radio.csv').open('w') as file:
        w=csv.writer(file,lineterminator='\n')
        w.writerow(['ceff_uF','esr_mOhm','deficit_us','vstart_V','vmin_V','reset_mV','esp_mV','phy_mV'])
        w.writerows(rows)
    print('Stress points below respective limits, not probabilities',*[sum(r[i]<0 for r in rows) for i in (-3,-2,-1)])
    print('Voltage at a device can be lower due to copper, GND bounce, ESL and simultaneous loads.')
    for v in (3.15,3.08):
        print(f'Provided example {v:g} V. Worst reset headroom B {(v-3.08*1.02)*1000:+.1f} mV, '
              f'C {(v-reset)*1000:+.1f} mV. PHY {(v-3.135)*1000:+.1f} mV.')


def simulate(c, current, duration):
    # Remove support from a source in equilibrium at 4.60 V loaded. Run long enough to see recovery.
    # Equilibrium source has R=100mΩ. The isolated loss is I*ESR + I*t/C.
    name = f'c{c}_a{current}_us{duration}'
    circuit = f"""U6 hold-up sensitivity, no controller model
Vsrc rail 0 DC {4.6+.1001*current}
Rsrc rail input .1
Sfeed input sys gate 0 isolated
.model isolated sw ron=.0001 roff=1e9 vt=.5 vh=.01
Vgate gate 0 pulse(1 0 2u 1n 1n {duration}u 200u)
Iload sys 0 {current}
Resr sys bulk .020
Cbank bulk 0 {c}u
.tran 10n 60u 0 10n
.meas tran vmin MIN v(sys) FROM=1u TO=55u
.control
run
set wr_singlescale
set wr_vecnames
wrdata {name}.dat v(sys) v(bulk) v(gate)
quit
.endc
.end
"""
    (OUT / (name+'.cir')).write_text(circuit)
    result = subprocess.run(['ngspice','-b',name+'.cir'], cwd=OUT, capture_output=True, text=True, check=True)
    match=re.search(r'vmin\s+=\s+([.\deE+-]+)',result.stdout)
    if not match:
        raise RuntimeError(result.stdout+result.stderr)
    vmin=float(match[1])
    ideal=4.6-current*(.020+duration/c)
    if abs(vmin-ideal)>.002:
        raise ValueError((name,vmin,ideal))
    return vmin


def plot():
    """Plot selected saved traces in SI units, keeping both sides of each switch event."""
    graph = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="414" viewBox="0 0 900 414">',
             '<rect width="900" height="414" fill="#fff"/>',
             '<g font-family="DejaVu Sans,sans-serif" fill="#182943" font-size="14">',
             '<text x="35" y="36" font-size="22" font-weight="bold">5V_SYS • Besleme geçişinde gerilim</text>',
             '<text x="35" y="62">ngspice  /  1,8 A sabit yük  /  33 µF  /  ESR 20 mΩ  /  Başlangıç 4,60 V</text>']
    def xy(t,v):
        return (75 + 19*t, 331 - (v-3.3)*160)
    for j in range(7):
        v=3.4+.2*j
        y=xy(0,v)[1]
        graph.append(f'<path d="M75 {y:.0f}h760" stroke="#d7e2ea"/>')
        graph.append(f'<text x="24" y="{y+5:.0f}">{v:.1f} V</text>')
    for t in range(0,41,5):
        graph.append(f'<text x="{xy(t,0)[0]}" y="346" text-anchor="middle">{t} µs</text>')
    for index, (gap,color) in enumerate([(5,'#00786d'),(10,'#1c58b4'),(20,'#b03b1f')]):
        data=(OUT/f'c33_a1.8_us{gap}.dat').read_text().splitlines()[1:]
        points=[(float(r[0])*1e6,float(r[1])) for r in map(str.split,data)]
        tmin,vmin=min(points, key=lambda pt:pt[1])
        points=sorted([*points[::12],(tmin,vmin)])
        path=' '.join('%.2f,%.2f'%xy(t,v) for t,v in points if t<=40)
        graph.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2.6"/>')
        x,y=xy(tmin,vmin)
        graph.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="{color}"/>')
        graph.append(f'<text fill="{color}" font-weight="bold" x="{85+index*265}" y="386">{gap} µs kesinti • {vmin:.3f} V</text>')
    graph.append('</g></svg>')
    (ROOT/'reports/rev-c/transfer.svg').write_text('\n'.join(graph)+'\n')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    (ROOT/"reports/rev-c").mkdir(parents=True, exist_ok=True)
    vstart = corners()
    dock()
    radio(vstart)
    thermal()
    print('ngspice switch-off scenario. Vmin at 5V_SYS, pre-step 4.60 V, ESR=20mOhm')
    print('Ceff(uF)  I(A)   gap5us    gap10us   gap20us')
    for c,i in product([22,33,66],[1.,1.8,2.]):
        print(f'{c:8} {i:5.1f} ', '  '.join(f'{simulate(c,i,t):7.4f}' for t in (5,10,20)))
    plot()
