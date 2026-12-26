#!/usr/bin/env python3
"""Count fitted parts and resolve manual assemblies that the automated BOM omits."""
from collections import Counter
import csv
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/'reports/rev-e'
FAB = ROOT/'out/fab/rev-e'


def build():
    with (REPORT/'assembly.csv').open() as f:
        rows = list(csv.DictReader(f))
    mounted = {(r['board'],r['ref']):r for r in rows if r['fit']!='DNP'}
    if len(set((r['board'],r['ref']) for r in rows)) != len(rows):
        raise ValueError('Duplicate assembly row')
    for board in ('core','dock-base','dock-contact'):
        with (FAB/f'maratus-{board}-bom.csv').open() as f:
            supplied = Counter((ref,r['LCSC Part #'],r['Comment']) for r in csv.DictReader(f)
                               for ref in r['Designator'].split(','))
        required = Counter((ref,r['LCSC'],r['MPN']) for (b,ref),r in mounted.items()
                           if b==board and r['fit']=='SMT')
        if required!=supplied:
            raise ValueError(f'{board} BOM count or order code mismatch')
    for key,mpn in [(('core','P1'),'KH-2.54FH-2X12P-H5.0'), (('dock-contact','P1'),'PZ254V-12-24P'),
                    (('dock-contact','J1'),'B10B-PH-K-S(LF)(SN)'), (('dock-base','J3'),'B10B-PH-K-S(LF)(SN)')]:
        if mounted[key]['MPN']!=mpn or mounted[key]['fit']!='manual':
            raise ValueError(f'Recheck manual assembly at {key}')
    manual = []
    for (board,ref),r in mounted.items():
        if r['fit']=='SMT':
            continue
        if r['fit']!='manual' or not r['MPN']:
            raise ValueError((board,ref))
        note = 'Omitted from automated assembly'
        qty = 1
        if (board,ref)==('core','P1'):
            note = '24-way socket on the back, level with the rear face: see docs/rear-socket.md'
        manual.append([board,ref,r['side'],r['MPN'],r['LCSC'],qty,note])
    manual.append(['cable','J3 to J1','cable','JST PH 10-way, straight through (pin 1 to pin 1), about 100 mm, AWG 24','',1,
                   'Ready-made, a housing at both ends. Check pin 1 to pin 1 with a meter before the first power-up.'])
    with (REPORT/'manual.csv').open('w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['board','ref','side','part','LCSC','qty per unit','instruction'])
        writer.writerows(manual)
    for name in ('manual.csv','assembly.csv'):
        shutil.copyfile(REPORT/name,FAB/name)
    print('PASS automated BOM quantity, codes and MPN versus populated assembly.')
    print('Review manual.csv. One socket, one pin header, two PH headers and one ready-made cable per system.')
    print('Not a purchase list. Verify cable, antenna, panel, magnets, hardware and assembly tolerances.')


if __name__=='__main__':
    build()
