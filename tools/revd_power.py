#!/usr/bin/env python3
"""Rev E component tolerance and load scenarios. Sources and assumptions in reports/rev-e/README.md.
Run after verify_revd.py. This is an analytical screen, not vendor switch models or a thermal field solution.
"""
from itertools import product
from pathlib import Path
import re
import subprocess
import check_transient as ct
import revd_limits as limits

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/revd/power'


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
    divider('U15 isolate release',31600,3920,.396,.404,15)
    divider('U15 disconnect     ',31600,3920,.387,.400,15)
    divider('U13 PWM, Vin >= Vo+1V',31200,10000,.7856,.8144,100)
    low, high = divider('U13 PSM spec, C=22uF ',31200,10000,.7816,.8224,100)
    divider('U13 PSM sensitivity incl assumed 25ppm/K x 65K per resistor',31200,10000,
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
            ]:
        for i in currents:
            loss = i*i*resistance
            print(f'{device} {i:g} A ohmic {loss:.3f} W  +{theta*loss:.1f} K')
    for device, theta, pout in [('Dock U9, U10 5.1 V @1.0A',60.2,5.1), ('Dock U9 5.1 V @1.7A',60.2,5.1*1.7), ('U13 3V3 @2A',45,3.3*2),('U8 BL @40mA',263.8,18.6*.040)]:
        for eff in [.85,.90,.95]:
            loss = pout*(1/eff-1)
            print(f'{device} {eff:.0%} efficiency scenario {loss:.3f} W  +{theta*loss:.1f} K')


def dock():
    low, typ, high = limits.output_range()
    (_, on, on_high), (off_low, off, _) = limits.enable_range(True), limits.enable_range(False)
    print('Dock U9 and U10 output', *(f'{v:.3f}' for v in (low,typ,high)), 'V (tps62933.pdf p.6, 1 % resistors)')
    print(f'They start at {on:.2f} V nominal, {on_high:.2f} V at most, and stop at {off:.2f} V nominal, {off_low:.2f} V at least, behind the input switch U11.')
    # 5.5 V: the highest 5 V a source may give. A stop is always above that, a start is above the stop.
    if not (off_low > 5.5 and on_high < 8.0 and high < 5.5):
        raise ValueError('Dock enable window')
    on1, off1, over, back = (limits.switch_window(n) for n in ('on', 'off', 'over', 'back'))
    for text, v in (('opens at', on1), ('closes at', off1), ('cuts above', over), ('comes back below', back)):
        print(f'U11 {text} {v[1]:.2f} V nominal, {v[0]:.2f} to {v[2]:.2f} V, at J1.')
    first, usual, last = limits.open_delay()
    print(f'It opens {1e3*usual:.0f} ms after a charger that stood at 5 V goes to 9 V: {1e3*first:.0f} ms at the earliest, {1e3*last:.0f} ms after the plug at the latest (C134). '
          'A USB PD charger has to be ready 285 ms after it began to raise the voltage, and until then a device may draw 500 mA.')
    dip = limits.dip_time()
    print(f'When 9 V falls back to 5 V, U11 closes after {dip[1]:.1f} s nominal, {dip[0]:.1f} to {dip[2]:.1f} s. After a shorter dip only the converters switch off and on, '
          'by their own enable, without the delay.')
    way = {v: limits.highest_on_the_way(v) for v in (14.25, 15., 20.)}
    print('A source that goes on to 15 or 20 V (R120 open) leaves the window before the enable pin has got to 1.183 V: '
          + ', '.join(f'{p:.2f} V at {v:g} V' for v, p in way.items()) + '. U11 does not open then.')
    if first < .285 or last > 3 or max(way.values()) > 1.183:
        raise ValueError('U11 opens too early or too late')
    # 9 V +/-5 % less the cable has to keep it open. It has to cut 15 and 20 V; 12 V -5 % may pass, all parts behind it stand 25 V.
    lowest9 = limits.input_amps(limits.PD_VOLTS[0]*limits.PD_AMPS, limits.PD_VOLTS[0])[1]
    if not (off1[0] > 5.5 and on1[2] < lowest9 and back[0] > limits.PD_VOLTS[2] and over[2] < 15*.95 and on1[2]-limits.SWITCH_R*2 > on_high):
        raise ValueError('input switch window')
    lim = limits.switch_limit()
    print(f'It cuts at {lim[1]:.2f} A nominal, {lim[0]:.2f} to {lim[2]:.2f} A, after 1.8 ms (1.1 to 3.2), and tries again by itself 110 ms later.')
    heat = limits.SWITCH_R*limits.PD_AMPS**2
    print(f'U11 at {limits.PD_AMPS:.1f} A: {1e3*limits.SWITCH_R*limits.PD_AMPS:.0f} mV, {heat:.2f} W, +{heat*74.5:.0f} K (74.5 K/W, tps25947.pdf p.8).')
    print('A source without 9 V stays at 5 V and never starts them. U8 asks for the highest PDO up to 9 V with 2 A or more (husb238.pdf p.9, p.10).')
    print('RVSET open asks for 20 V: U11 stays closed; D1 (22 V stand-off) carries nothing, U8 stands 30 V and U11 28 V. Check R120 first all the same.')
    trip = limits.light_limit()
    print(f'Light switch U2 limits between {trip[0]:.2f} and {trip[1]:.2f} A; the LEDs get {limits.LIGHT:.2f} A on average.')
    base = ct.load(ROOT/'hardware/dock-base/maratus-dock-base.kicad_pcb')
    core_c, led_c, vin = (ct.rail_c(base,n,True)*1e6 for n in ('5V_DOCK','5V_LED','9V_SW'))
    attach = ct.rail_c(base,'VBUS_9V')*1e6                    # C117, C131 without bias: U11 is closed
    print(f'Capacitance under bias: outputs {core_c:.1f} and {led_c:.1f} uF (TI: 20 typical, 10 at least), input at 9 V {vin/2:.1f} uF each.')
    print(f'At the plug hang {attach:.1f} uF, U11 closed; USB Type-C allows a sink 10 uF before the contract.')
    if not .9 < attach*1.2 < 10:
        raise ValueError('capacitance at J1')
    rate = [2000/2200*i/2.21/c for i, c in ((.81, 1.1), (2.21, 1.), (3.82, .9))]      # V/ms: p.30 equation 4, I(dVdt) of p.11, C132 10 %
    nominal = ct.rail_c(base,'9V_SW')*1e6
    print('U11 raises 9V_SW with ' + ', '.join(f'{r:.2f}' for r in rate) + f' V/ms (slowest, typical, fastest): {9/rate[1]:.0f} ms, '
          f'at most {nominal*1.2*rate[2]:.0f} mA into {nominal:.0f} uF.')
    for i in (1.7, 1.21):
        c = vin/2*.8e-6
        print(f'Input ripple at {i:.2f} A: {i*.25/(c*450e3)*1e3:.0f} mV; coil ripple {typ*(1-typ/9)/(4.7e-6*.8*450e3):.2f} A at most, 0.3 A needed (p.31).')
    if min(core_c,led_c)*.8 < 10:
        raise ValueError('TPS62933 capacitance')
    print('Loop, start-up into the Core and load steps of U9 and U10 are not simulated: measure them.')
    parts = ct.load(ROOT/'hardware/core/maratus-core.kicad_pcb')
    co = ct.rail_c(parts,'PHY_3V3',True)*1e6
    cin = ct.rail_c([r for r in parts if r[0]=='C509'],'5V_SYS',True)*1e6
    lo,hi=3.3*.985,3.3*1.015
    print(f'U17 TPS7A20 DBV. 3.6..6 V, 1..300 mA accuracy screen {lo:.4f}..{hi:.4f} V. '
          f'IP101GRI R01 Table 10 DC margin {1000*min(lo-3.135,3.465-hi):.1f} mV before copper and GND drop.')
    print(f'U17 estimated capacitance under bias, C509 {cin:.2f} uF, all output {co:.2f} uF.')
    cap=ct.rail_c(parts,'PHY_3V3')*1e6
    # 20% initial and 15% temperature reductions for sensitivity only.
    reduced=co*.8*.85
    print(f'Total nominal PHY {cap:.2f} uF. At 120% {cap*1.2:.2f} uF. Bias x0.80 x0.85 {reduced:.2f} uF. '
          'SBVS338H effective 0.47..200 uF, ESR <=100 mOhm.')
    if not (.47<=reduced<=co<=cap*1.2<=200 and cin>=1 and 3.135<lo<hi<3.465):
        raise ValueError('PHY LDO')
    # IP101G-DS-R01 tables 10,11. P4 datasheet, DC characteristics.
    # A common source removes opposite regulator tolerance corners, not the pad-to-pad losses.
    print(f'Independent rails, worst specified P4 VOH - PHY VIH {1000*.8*(3.212-hi):+.1f} mV.')
    print('Shared U17 IO4/6. P4 VOHmin and PHY VIHmin both 0.8 VDD, ideal static high margin 0 mV.')
    print(f'PHY VOH to P4 VIH {(0.9-0.75)*lo*1000:.1f} mV, P4 VOL to PHY VIL {(0.2-0.1)*lo*1000:.1f} mV.')
    print('Verify actual high levels, GND shift, drive and timing with traffic. No positive guaranteed forward margin.')
    print('U17 SBVS338H DBV θJA 187.1 K/W on JEDEC board, 5.25 V input, minimum output corner.')
    for amps in (.06,.08,.16,.26):
        p=(5.25-lo)*amps
        print(f'U17 {amps:.3f} A, {p:.3f} W, estimated standalone rise {p*187.1:.1f} K')
    print('260 mA is an envelope with 100 mA on each bank. Do not use exposed GPIOs as additional power outputs.')
    print('PHY deficit from U17 low DC corner at 80 mA, assumed ESR 25 mOhm. LDO frozen during delay.')
    for dt in (2,5,10,20,40):
        print(f'{dt} us {lo-limits.PHY*(.025+dt/co):.4f} V, reduced C {lo-limits.PHY*(.025+dt/reduced):.4f} V')
    print(f'U17 estimated charging current at 1 ms with 120% nominal C, {cap*1.2*hi:.0f} mA plus load. '
          'Measure startup at pins. The 1 uF TI timing test excludes this load.')


def radio(vstart):
    """Incremental C5 pulse. Buck response approximated by delayed current, not a guessed control loop.
    Check the exact charge deficit at the end of a flat step against an independent transient solve.
    """
    import csv
    step = .403
    reset = 2.93 * 1.02
    print('3V3 radio sensitivity. ΔI=403 mA hypothetical rectangular deficit. TI models are in buck.txt.')
    print('Effective µF  ESR mΩ  delay µs  Vmin  mV above reset / ESP at worst initial PSM voltage')
    rows = []
    pcb = ct.load(ROOT/'hardware/core/maratus-core.kicad_pcb')
    estimate = round(1e6*ct.rail_c(pcb,'3V3',True),3)
    print('Last two C values use fitted biased parts and then add 50% of module nominal.')
    for c,esr,dt in product([33,50,66,estimate,round(estimate+ct.C5_OWN*5e5,3)], [.010,.025,.050], [2,5,10,15,20]):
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
        margins = [round((minimum-x)*1000,2) for x in [reset,3.]]
        rows.append([c, round(esr*1000),dt,round(vstart,6),minimum,*margins])
        if esr == .025:
            print(f'{c:12} {esr*1e3:7.0f} {dt:9} {minimum:7.4f}', *margins)
    with (ROOT/'reports/rev-e/radio.csv').open('w') as file:
        w=csv.writer(file,lineterminator='\n')
        w.writerow(['ceff_uF','esr_mOhm','deficit_us','vstart_V','vmin_V','reset_mV','esp_mV'])
        w.writerows(rows)
    print('Stress points below respective limits, not probabilities',*[sum(r[i]<0 for r in rows) for i in (-2,-1)])
    print('Voltage at a device can be lower due to copper, GND bounce, ESL and simultaneous loads.')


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
             '<text x="35" y="36" font-size="22" font-weight="bold">5V_SYS • Voltage during the supply transfer</text>',
             '<text x="35" y="62">ngspice  /  1.8 A constant load  /  33 µF  /  ESR 20 mΩ  /  start at 4.60 V</text>']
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
        graph.append(f'<text fill="{color}" font-weight="bold" x="{85+index*265}" y="386">{gap} µs gap • {vmin:.3f} V</text>')
    graph.append('</g></svg>')
    (ROOT/'reports/rev-e/transfer.svg').write_text('\n'.join(graph)+'\n')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    (ROOT/"reports/rev-e").mkdir(parents=True, exist_ok=True)
    vstart = corners()
    dock()
    radio(vstart)
    thermal()
    print('ngspice switch-off scenario. Vmin at 5V_SYS, pre-step 4.60 V, ESR=20mOhm')
    print('Ceff(uF)  I(A)   gap5us    gap10us   gap20us')
    for c,i in product([22,33,66],[1.,1.8,2.]):
        print(f'{c:8} {i:5.1f} ', '  '.join(f'{simulate(c,i,t):7.4f}' for t in (5,10,20)))
    plot()
