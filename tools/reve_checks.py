#!/usr/bin/env python3
"""Rev E checks on saved PCB copper, exported assembly and the pin header's position. The Core is revision E5, the Dock's two boards E11."""
import csv
from collections import Counter
from itertools import product
import json
from math import dist
from pathlib import Path
import re
import sys
from zipfile import ZipFile

import pcbnew as k

ROOT = Path(__file__).resolve().parents[1]
SHIELD = '/dock-base/CHASSIS'
REVISION = {'core': 'E5', 'dock-base': 'E11', 'dock-contact': 'E11'}


def board(name):
    return k.LoadBoard(str(ROOT / 'hardware' / name / f'maratus-{name}.kicad_pcb'))


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def contacts():
    # PCB front view, x right/y down: M2 holes and the pin header of the contact board.
    b = board('dock-contact')
    holes = {f.GetReference(): k.ToMM(next(iter(f.Pads())).GetPosition()) for f in b.GetFootprints()
             if re.fullmatch(r'H\d', f.GetReference())}
    pins = {p.GetNumber(): k.ToMM(p.GetPosition()) for p in b.FindFootprintByReference('P1').Pads() if p.GetNumber()}
    require(len(holes) == 4 and len(pins) == 24, 'contact board')
    return dict(holes=holes, pins=pins)


def separation(b):
    # Query KiCad's copper shapes, including the *filled* reference planes.
    # A separate .kicad_dru constraint applies during zone refill and full DRC.
    for layer in b.GetEnabledLayers().CuStack():
        shapes = [(p.GetNetname(), p.GetEffectiveShape(layer))
                  for f in b.GetFootprints() for p in f.Pads() if p.IsOnLayer(layer) and p.GetNetname()]
        shapes.extend((t.GetNetname(), t.GetEffectiveShape(layer)) for t in b.GetTracks() if t.IsOnLayer(layer))
        shapes.extend((z.GetNetname(), z.GetFilledPolysList(layer)) for z in b.Zones()
                      if z.IsOnLayer(layer) and not z.GetIsRuleArea())
        shield = [s for net, s in shapes if net == SHIELD]
        others = [s for net, s in shapes if net != SHIELD]
        require(shield and others, 'missing shield or other copper')
        low, high = 0, 5000000
        while high - low > 1:
            mid = (low + high) // 2
            if any(a.Collide(c, mid) for a in shield for c in others):
                high = mid
            else:
                low = mid
        require(500000 <= low < 4999999, (b.GetLayerName(layer), low))
        print(f'PASS shield to other copper {b.GetLayerName(layer)} {low / 1e6:.6f} mm. Project minimum 0.500 mm.')


def thresholds(upper, lower, dt):
    # TPS3700 p.6, INB-. +/-15 nA at VI=0.1 V is a sensitivity case at trip.
    def extremes(r):
        return [r * (1 + e * .001) * (1 + s * 25e-6 * dt) for e, s in product((-1, 1), repeat=2)]

    def band(trip):
        vs = [v * (1 + a/b) + i*a for v, a, b, i in
              product(trip, extremes(upper), extremes(lower), (-15e-9, 15e-9))]
        return min(vs), max(vs)

    return band((.396, .404)), band((.387, .400))


def violations(rise, fall):
    # USB 2.0 Connect Timing ECN, Table 7-7: peripheral session valid.
    # Type-C 2.5 Table 4-3: adopt the 5 V sink detach window for the data switch.
    # U15 does not implement the Type-C state machine. The last bound is a
    # local guard against a D+ pull-up feeding D701.5 with the Dock powered.
    return {name for name, ok in [
        ('session', .8 <= rise[0] <= rise[1] <= 4.0),
        ('detach', .8 <= fall[0] <= fall[1] <= 3.67),
        ('D701', fall[0] > 3.30 * 1.015),
    ] if not ok}


def service(core, upper, lower):
    # Verify the specific circuit that the threshold calculation assumes.
    for ref, value in [('U15','TPS3700DDCR'), ('U14','TS3USB31ERSER'), ('D701','USBLC6-2SC6'),
                       ('U17','TPS7A2033PDBVR'), ('R707','10k'), ('R701','22R'), ('R702','22R')]:
        fp = core.FindFootprintByReference(ref)
        require(fp and not fp.IsDNP() and fp.GetValue() == value, (ref, value))
    paths = {
        'VBUS': 'J1.A4 J1.A9 J1.B4 J1.B9 D701.5 R708.1 R113.1 U6.2 C101.1',
        '/misc/VBUS_DIV': 'R708.2 R709.1 U15.4',
        'GND': 'R709.2 D701.2 U15.2 U15.3 U14.4',
        '3V3': 'R707.1 U15.5 U14.8',
        '/misc/USB_ISOLATE': 'U15.6 U14.1 R707.2',
        '/USBC_CONN_DP': 'D701.1 D701.6 J1.A6 J1.B6 U14.2',
        '/USBC_CONN_DN': 'D701.3 D701.4 J1.A7 J1.B7 U14.6',
        '/misc/USB_LINK_DP': 'U14.3 R701.1',
        '/misc/USB_LINK_DN': 'U14.5 R702.1',
        '/USBC_DP': 'R701.2 U1.53',
        '/USBC_DN': 'R702.2 U1.52',
        'PHY_3V3': 'U1.62 U17.5 TP501.1',
    }
    for net, pins in paths.items():
        for key in pins.split():
            ref, number = key.split('.')
            pad = core.FindFootprintByReference(ref).FindPadByNumber(number)
            require(pad and pad.GetNetname() == net, (key, net))
    print('PASS J1, D701, U15 comparator B, U14 active-low OE, USB D+/D- and P4 IO4 supply.')
    for dt in (0, 65, 100):
        rise, fall = thresholds(upper, lower, dt)
        bad = violations(rise, fall)
        require(not bad, (bad, dt, rise, fall))
        print(f'PASS U15 |dT| {dt} K, attach {rise[0]:.5f}..{rise[1]:.5f} V, '
              f'detach {fall[0]:.5f}..{fall[1]:.5f} V.')
    print(f'Worst static headroom in mV: session {(4-rise[1])*1000:.1f}, '
          f'detach {(3.67-fall[1])*1000:.1f}, D701 {(fall[0]-3.3495)*1000:.1f}.')
    # Direct J1 power with a suitably rated data source. Cable IR sensitivity
    # per Type-C 2.5 section 4.4.1. Exclude Dock control current and accessory.
    from revd_limits import AUDIO, CORE_LIMIT, load
    # The Core reads its own source's class: full sound needs a 3 A source, at 1.5 A the firmware holds the level to -6 dB (0.15 A).
    for source, rating, sound in [(4.75, 1.5, .150), (5.0, 1.5, .150), (4.75, 3., AUDIO), (5.0, 3., AUDIO)]:
        need = lambda v: load(v, .85, 1., False) + sound
        vsys = source
        for _ in range(60):
            amps = need(vsys)
            vbus = source - .25 * amps
            vsys = vbus - .085 * amps
        require(abs(amps-need(vsys)) < 1e-6 and amps < min(rating, CORE_LIMIT) and
                vbus > max(rise[1], fall[1]), (source, rating, amps, vbus))
        print(f'PASS J1 gate, {source:.2f} V {rating:g} A source, sound {sound:.2f} A, {amps:.3f} A, VBUS {vbus:.3f} V, 5V_SYS {vsys:.3f} V.')
    for wrong, expected in [(3010, {'session','detach'}), (3400, {'session','detach'}), (4990, {'D701'})]:
        require(violations(*thresholds(upper, wrong, 100)) == expected, ('negative case', wrong))
    print('PASS negative cases: 3010 and 3400 ohms rejected on both USB windows, 4990 on D701 guard.')
    print('Static sensitivity only. 0.1%, 25 ppm/K, ±15 nA. Check actual current permission, rail dynamics,')
    print('USB enumeration, reverse current and Type-C state transitions with a prototype.')


def stencil(data):
    # KiCad 10 X2 top paste uses tagged flashes. Compare shape and coordinates
    # per part, independent of ordering and of aperture number assignment.
    require('%MOMM*%' in data and '%FSLAX46Y46*%' in data and f",{REVISION['core']}*%" in data, 'paste header')
    shapes = dict(re.findall(r'^%ADD(\d+)(.+)\*%$', data, re.M))
    ref, current = None, None
    items = Counter()
    for line in data.splitlines():
        if line.startswith('%TO.C,'):
            ref = line[6:-2]
        elif line == '%TD*%':
            ref = None
        elif re.fullmatch(r'D\d+\*', line):
            current = shapes[line[1:-1]]
        elif line.startswith(('X','Y','G36')):
            require(ref and current and line.endswith('D03*'), ('unexpected paste format', line))
            items[ref, current, line] += 1
    return items


def cam(rows):
    for name in ('core', 'dock-base', 'dock-contact'):
        with ZipFile(ROOT / 'out/fab/rev-e' / f'maratus-{name}-gerber.zip') as pack:
            require({f'maratus-{name}-F_Paste.gtp', f'maratus-{name}-B_Paste.gbp'} <= set(pack.namelist()),
                    (name, 'missing paste file'))
            for member in pack.namelist():
                if member.endswith(('.drl', '.gbrjob')):
                    continue
                data = pack.read(member).decode()
                require(re.search(rf'%TF\.ProjectId,[^*]+,{REVISION[name]}\*%', data), (member, 'stale Gerber revision'))
                if name != 'core' and member.endswith(('.gtp', '.gbp')):
                    side = 'front' if member.endswith('.gtp') else 'back'
                    ids = set(re.findall(r'%TO\.C,([^*]+)\*%', data))
                    fitted = {r for (b,r), row in rows.items()
                              if b == name and row['fit']=='SMT' and row['side']==side}
                    require(ids == fitted, (side, ids ^ fitted))
                    print(f'PASS {name} {side} paste Gerber references match {len(ids)} placements.')
            if name == 'core':
                raw = stencil(pack.read('maratus-core-F_Paste.gtp').decode())
                populated = stencil((ROOT / 'out/fab/rev-e/maratus-core-fitted-F_Paste.gtp').read_text())
                fitted = {r for (b,r), row in rows.items() if b == name and row['fit']=='SMT'}
                removed = raw - populated
                require({key[0] for key in populated} == fitted and not (populated - raw)
                        and Counter(k[0] for k in removed.elements()) == Counter(R314=2, R315=2, R508=2),
                        'Core stencil geometry or population')
                print(f'PASS Core separate stencil {len(fitted)} parts, {populated.total()} flashes, only six DNP apertures omitted.')
            if name == 'dock-contact':
                drill = pack.read('maratus-dock-contact-NPTH.drl').decode()
                holes = {(float(x), -float(y)) for x,y in re.findall(r'X([0-9.]+)Y(-[0-9.]+)', drill)}
                require('T1C2.200' in drill and holes == {tuple(round(v, 3) for v in p) for p in contacts()['holes'].values()}, ('M2 drills', holes))
    print('PASS revision identifiers in all three Gerber sets, M2 holes of the contact board.')


def check():
    core, base, contact = board('core'), board('dock-base'), board('dock-contact')
    with (ROOT / 'reports/rev-e/assembly.csv').open() as f:
        rows = {(r['board'], r['ref']): r for r in csv.DictReader(f)}
    cam(rows)
    for name, ref, value, mpn, code in [
        ('core','R708','31.6k 0.1%','RT0402BRD0731K6L','C852720'),
        ('core','R709','3.92k 0.1%','TNPW04023K92BEED','C4000048'),
        ('core','L401','4.7uH LPS4018-472MRC','LPS4018-472MRC','C4153163'),
        ('dock-contact','J2','S3B-PH-SM4-TB','S3B-PH-SM4-TB(LF)(SN)','C265101'),
        ('dock-contact','U1','SN74LVC1T45DRLR','SN74LVC1T45DRLR','C352970'),
        ('core','R119','31.2k 0.1%','TNPW040231K2BEED','C2088574'),
        ('core','R120','10k 0.1%','RT0402BRD0710KL','C190095'),
        ('core','U2','ESP32-C5-WROOM-1U-N16R8','ESP32-C5-WROOM-1U-N16R8-V1.2','C54951857'),
        ('dock-contact','U3','TPS3700DSET','TPS3700DSET','C2869244'),
        ('dock-contact','TH101','10k NTC B3380','NCP15XH103F03RC','C77131'),
        ('dock-base','U11','TPS259474ARPWR','TPS259474ARPWR','C3662807'),
        ('dock-base','D1','SMAJ22CA','SMAJ22CA','C113961'),
        ('dock-base','R103','1M 1% HV','RV1206FR-071ML','C706459')]:
        row = rows[name, ref]
        fp = {'core': core, 'dock-base': base, 'dock-contact': contact}[name].FindFootprintByReference(ref)
        require(fp.GetValue() == value and (row['fit'], row['MPN'], row['LCSC']) == ('SMT', mpn, code), row)
    print('PASS R119, R120, R708, R709, L401, U2; U11, D1, R103 of the Dock base board; J2, U1, U3, TH101 of the contact board: fitted MPNs and codes.')
    service(core, *(float(rows['core', r]['value'].split('k')[0])*1000 for r in ('R708','R709')))
    tests = []
    for ref, net in [('TP501','PHY_3V3'), ('TP502','GND')]:
        fp = core.FindFootprintByReference(ref)
        pad, = fp.Pads()
        require(pad.GetNetname() == net and pad.IsOnLayer(k.F_Mask) and pad.IsOnLayer(k.F_Cu)
                and min(k.ToMM(pad.GetSize())) >= 1., ref)
        tests.append(k.ToMM(pad.GetPosition()))
    output = core.FindFootprintByReference('U17').FindPadByNumber('5')
    require(output.GetNetname() == 'PHY_3V3' and dist(k.ToMM(output.GetPosition()), tests[0]) < 3
            and dist(*tests) < 2.5, tests)
    print(f'PASS U17.5 to TP501 {dist(k.ToMM(output.GetPosition()), tests[0]):.3f} mm, TP501 to GND TP502 {dist(*tests):.3f} mm.')
    bleed = base.FindFootprintByReference('R103')
    require(bleed.GetFPIDAsString() == 'Resistor_SMD:R_1206_3216Metric' and
            {p.GetNetname() for p in bleed.Pads()} == {SHIELD, 'GND'}, 'chassis bleed')
    separation(base)
    print('No voltage withstand, IEC ESD or insulation qualification inferred.')


if __name__ == '__main__':
    if sys.argv[1:] == ['--contacts']:
        print(json.dumps(contacts()))
    else:
        check()
