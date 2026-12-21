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
    # Physical quantity differs from placement count at P1. J1 is a solder
    # termination for wire ends. PHR-8 and the crimps fit the J3 end only.
    for key,mpn in [(('core','P1'),'1942-0-00-15-00-00-03-0'),
                    (('dock-contact','J1'),'PHR-8'), (('dock-base','J3'),'B8B-PH-K-S(LF)(SN)')]:
        if mounted[key]['MPN']!=mpn or mounted[key]['fit']!='manual':
            raise ValueError(f'Recheck manual assembly at {key}')
    if sum(r['MPN']=='BWCD-L5.0W2.0H2.5' for r in mounted.values())!=14:
        raise ValueError('Check spring population')
    manual = []
    for (board,ref),r in mounted.items():
        if r['fit']=='SMT':
            continue
        if r['fit']!='manual' or not r['MPN']:
            raise ValueError((board,ref))
        note = 'Omitted from automated assembly'
        qty = 1
        if (board,ref)==('core','P1'):
            qty,note = 20,'One flat target at each position'
        if (board,ref)==('dock-contact','J1'):
            note = 'Wire ends soldered to J1. Housing goes on the Dock J3 end.'
        manual.append([board,ref,r['side'],r['MPN'],r['LCSC'],qty,note])
    manual.extend([
        ['harness','J3','crimp','SPH-002T-P0.5S','',8,'JST PH terminal option for PHR-8, insulation OD 0.8 to 1.5 mm'],
        ['harness','J1 to J3','wire','TBD','',8,'Select gauge and cut length on sample. Preserve TX and RX pairs.'],
    ])
    with (REPORT/'manual.csv').open('w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['board','ref','side','part','LCSC','qty per unit','instruction'])
        writer.writerows(manual)
    for name in ('manual.csv','assembly.csv'):
        shutil.copyfile(REPORT/name,FAB/name)
    print('PASS automated BOM quantity, codes and MPN versus populated assembly.')
    print('Review manual.csv. 20 flat targets, 14 spring pins, one PH housing and eight crimps per system.')
    print('Not a purchase list. Verify wire, antenna, panel, magnets, hardware and assembly tolerances.')


if __name__=='__main__':
    build()
