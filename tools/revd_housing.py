#!/usr/bin/env python3
"""Parametric thermal screen. Reduce rear heat rejection and vary sustained loads."""
from pathlib import Path
import re
from check_thermal import housing

REPORTS = Path(__file__).resolve().parents[1]/'reports/rev-e'


def load(label):
    text = (REPORTS/(label+'.txt')).read_text()
    return float(re.search(r'Heat put in: ([0-9.]+) W',text)[1])


if __name__ == '__main__':
    base, stress = load('thermal'),load('thermal-stress')
    # Reproduce both plate means at reported loads within rounding error.
    if any(abs(housing(w)[0]-float(re.search(r'board mean ([0-9.]+) K',(REPORTS/f'{label}.txt').read_text())[1]))>.65
           for label,w in [('thermal',base),('thermal-stress',stress)]):
        raise ValueError('Case loads differ from plate reports')
    print('Steady states, room 25 C. Rear factor scales exterior heat rejection, including radiation.')
    print('0.50 and 0.25 are sensitivity assumptions, not measured dock coverage. No heat from the Dock added.')
    print('Dim uses half LED power and half boost loss. Limited also assumes U1/U2 return to 0.533/0.30 W.')
    print('+lit adds the light line at the firmware limit, 0.10 A at 5 V, all of it on the board, with half LED power in the panel.')
    print('Other board losses held at stress values. Temperatures are estimates, board means are not junctions.')
    print('rear   case    boardW panelW  meanPCB  panel  rear  glass   C')
    for factor in (1,.5,.25):
        previous = 0.
        for name, board, panel in [('nominal',base,.84),('stress',stress,.84),
                                   ('nom+lit',base+.5,.47),('str+lit',stress-.095+.5,.47),
                                   ('dim',stress-.095,.47),('limited',stress-.095-.883,.47)]:
            temps = housing(board,panel,rear_factor=factor)
            print(f'{factor:.2f} {name:>8} {board:6.2f} {panel:6.2f}  ',*(f'{25+t:5.1f}' for t in temps))
            if name in ('dim','limited') and temps[0]>=previous:
                raise ValueError('Thermal trend')
            previous=temps[0]
    print('Repeat on the finished assembly, in free air and docked. At 40 C ambient add about 15 K in this linearized model.')
