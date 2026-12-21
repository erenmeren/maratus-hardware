#!/usr/bin/env python3
"""Rev E checks on saved PCB copper, exported assembly and actual populated spring positions."""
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


def board(name):
    return k.LoadBoard(str(ROOT / 'hardware' / name / f'maratus-{name}.kicad_pcb'))


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def contacts():
    # PCB front view, x right/y down. The 3D test converts to its own u/v coordinates.
    b = board('dock-contact')
    holes, pins = {}, {}
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref in ('H1', 'H2'):
            p, = f.Pads()
            require(k.ToMM(p.GetDrillSize()) == (2.2, 2.2), ref)
            holes[ref] = k.ToMM(p.GetPosition())
        if ref.startswith('P'):
            p, = f.Pads()
            pins[ref] = [*k.ToMM(p.GetPosition()), not f.IsDNP()]
    require(len(holes) == 2 and len(pins) == 20 and sum(p[2] for p in pins.values()) == 14, 'spring field')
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


def service(upper, lower):
    # TI TPS3700 electrical characteristics, INB-. Include a sensitivity case
    # for the input current (specified at 0.1 V) and independent resistor TCRs.
    for dt in (0, 100):
        def extremes(r):
            return [r * (1 + e * .001) * (1 + s * 25e-6 * dt) for e, s in product((-1, 1), repeat=2)]
        for slope, trip in [('attach', (.396, .404)), ('detach', (.387, .400))]:
            voltages = [v * (1 + a/b) + i*a for v, a, b, i in
                        product(trip, extremes(upper), extremes(lower), (-15e-9, 15e-9))]
            require(4.35 < min(voltages) <= max(voltages) < 4.75, (slope, min(voltages), max(voltages)))
            print(f'PASS U15 {slope}, |dT| {dt} K, {min(voltages):.4f} to {max(voltages):.4f} V.')
    print('Static scenario. 0.1%, 25 ppm/K, ±15 nA. No guarantee for transients or host enumeration.')


def stencil(data):
    # KiCad 10 X2 top paste uses tagged flashes. Compare shape and coordinates
    # per part, independent of ordering and of aperture number assignment.
    require('%MOMM*%' in data and '%FSLAX46Y46*%' in data and ',E*%' in data, 'paste header')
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
                require(re.search(r'%TF\.ProjectId,[^*]+,E\*%', data), (member, 'stale Gerber revision'))
                if name == 'dock-base' and member.endswith(('.gtp', '.gbp')):
                    side = 'front' if member.endswith('.gtp') else 'back'
                    ids = set(re.findall(r'%TO\.C,([^*]+)\*%', data))
                    fitted = {r for (b,r), row in rows.items()
                              if b == name and row['fit']=='SMT' and row['side']==side}
                    require(ids == fitted, (side, ids ^ fitted))
                    print(f'PASS Dock {side} paste Gerber references match {len(ids)} placements.')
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
                require('T1C2.200' in drill and holes == {(1.75, 3.60), (36., 4.50)}, 'keyed M2 drills')
    print('PASS Rev E identifiers in all three Gerber sets and asymmetric M2 NPTH coordinates.')


def check():
    core, base = board('core'), board('dock-base')
    with (ROOT / 'reports/rev-e/assembly.csv').open() as f:
        rows = {(r['board'], r['ref']): r for r in csv.DictReader(f)}
    cam(rows)
    for name, ref, value, mpn, code in [
        ('core','R708','31.6k 0.1%','RT0402BRD0731K6L','C852720'),
        ('core','R709','3.01k 0.1%','RT0402BRD073K01L','C852757'),
        ('core','L401','4.7uH LPS4018-472MRC','LPS4018-472MRC','C4153163'),
        ('dock-base','R103','1M 1% HV','RV1206FR-071ML','C706459')]:
        row = rows[name, ref]
        fp = (core if name == 'core' else base).FindFootprintByReference(ref)
        require(fp.GetValue() == value and (row['fit'], row['MPN'], row['LCSC']) == ('SMT', mpn, code), row)
    print('PASS R708, R709, R103 and L401 fitted MPNs and codes.')
    service(*(float(rows['core', r]['value'].split('k')[0])*1000 for r in ('R708','R709')))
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
