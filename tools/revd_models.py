#!/usr/bin/env python3
"""Bind the finite-difference geometry and SPICE model inputs to the final populated artwork."""
import json
from pathlib import Path
import re

import pcbnew as k
import check_em as em
import check_transient as ct
from check_power import CASES

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT/'hardware/core/maratus-core.kicad_pcb'


def shape(polygons):
    union = k.SHAPE_POLY_SET()
    for outline in polygons:
        poly = k.SHAPE_POLY_SET()
        poly.NewOutline()
        for x,y in outline:
            poly.Append(round(x*1e6),round(y*1e6))
        union.BooleanAdd(poly)
    return union


def fields():
    job = json.loads((ROOT/'out/em/job.json').read_text())
    if set(job)!=set(em.CASES):
        raise ValueError('EM case list')
    for name,(nets,box,layers,what) in em.CASES.items():
        actual = json.loads(json.dumps({**em.extract(BOARD,nets,box,layers),'what':what}))
        old = job[name]
        worst = 0.
        for field in ['copper','mask']:
            new_polys = actual.pop(field)
            old_polys = old.pop(field)
            if new_polys.keys()!=old_polys.keys():
                raise ValueError((name,field,'layers'))
            for layer,polys in new_polys.items():
                a,b = shape(polys),shape(old_polys[layer])
                # Compare the covered regions regardless of starting vertex and polygon order.
                # Integer clipping can round vertices by one internal unit (1 nm).
                combined = a.Area()+b.Area()
                a.BooleanIntersection(b)
                delta = abs(combined-2*a.Area())/1e12
                worst = max(worst,delta)
                if delta>1e-6:
                    raise ValueError((name,field,layer,delta))
        actual['vias'].sort()
        old['vias'].sort()
        if actual!=old:
            raise ValueError((name, 'check stack, vias, ports and other FDTD inputs'))
        print(f'PASS {name}. Stack, vias and port geometry match. Largest Cu/mask area discrepancy {worst:.3g} mm² (screen 1e-6 mm²).')


def supplies():
    parts = ct.load(BOARD)
    def value(kind,a,b='GND'):
        (result,) = [ct.num(v) for r,v,n,_,_ in parts if r.startswith(kind) and r[1:].isdigit() and n=={a,b}]
        return result
    hp = next(c[2]['U1'] for c in CASES if c[0]=='VDD_HP')
    for rail,div,coil,peak,scenarios in [
        ('3V3','BUCK3V3_FB','L101',ct.I33_PEAK,{'A1':(1.,.5,False),'A3':(1.,1.,True),'A4':(1.,1.,True)}),
        ('VDD_HP','FB_DCDC','L201',hp,{'B1':(1.,0,False),'B2':(.8,0,False),'B3':(1.,0,True)})]:
        inductor = next(v for r,v,_,_,_ in parts if r==coil)
        for name,(scale,own,top) in scenarios.items():
            deck = (ROOT/'out/spice'/f'{name}.cir').read_text()
            fields = {ln.split()[0]:ln.split()[-1] for ln in deck.splitlines() if ln}
            bank=scale*ct.rail_c(parts,rail,True,top)+own*ct.C5_OWN
            expected = dict(C1=bank,R1=value('R',rail,div),R2=value('R',div),L1=ct.num(inductor),
                            RL=ct.COILS[inductor.split()[1]][0])
            if rail=='3V3':
                expected['CSS']=value('C','BUCK3V3_SS')
            else:
                expected['Cff']=value('C',rail,div)
            for component,v in expected.items():
                if float(fields[component])!=float(format(v,'.6g' if component in ('R1','R2') else '.4g')):
                    raise ValueError((name,component,v,fields[component]))
            load=list(map(float,re.search(r'Iload out 0 PWL\(([^)]+)\)',deck)[1].split()))[1::2]
            if max(load)!=peak or (rail=='3V3' and abs(load[4]-load[2]-ct.C5_STEP)>1e-9):
                raise ValueError((name,'load waveform',load))
            print(f'PASS {name} {rail}, {bank*1e6:.3f} uF. Divider, inductor, DCR, SS or feedforward and peak {peak:.3f} A match.')


if __name__=='__main__':
    fields()
    supplies()
