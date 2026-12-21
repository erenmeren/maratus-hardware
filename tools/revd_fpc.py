#!/usr/bin/env python3
"""Check the as-built J2 footprint directly against the panel drawing and pin table."""
import math
from pathlib import Path

import pcbnew as k
import mech as m

# Startek KD040WXFID017 v1.2 page 7 in panel order, independent of the KiCad symbol.
PANEL = ('-', 'LED_K', '-', 'LED_A', '-', '3V3', 'LCD_IOVCC', 'LCD_TE', 'LCD_RESX', 'GND',
         'DSI_D1_P', 'DSI_D1_N', 'GND', 'DSI_CLK_P', 'DSI_CLK_N', 'GND', 'DSI_D0_P', 'DSI_D0_N', 'GND', 'GND')


def check():
    board = k.LoadBoard(str(Path(__file__).resolve().parents[1]/'hardware/core/maratus-core.kicad_pcb'))
    j = board.FindFootprintByReference('J2')
    if (j.GetValue() != 'FH34SRJ-20S-0.5SH(50)' or j.IsFlipped() or j.IsDNP()
            or j.GetOrientationDegrees() % 360 != 180):
        raise ValueError('Unexpected J2 or opening direction')
    # Width and contact pitch from the dimensioned drawing (page 6) and Hirose FH34 p.5.
    # The two parallel bends do not change X. The FRONT view puts 20 at the left.
    if not (.27 <= m.FPC_END_T <= .33 and m.LCD_TAIL_W == 10.5 and m.TAIL_FOLD_Y < m.FFC_MOUTH_Y):
        raise ValueError('FPC nominal dimensions or insertion direction')
    pins = [p for p in j.Pads() if p.GetNumber().isdigit()]
    if len(pins)!=20:
        raise ValueError('J2 contact count')
    print('Startek KD040WXFID017 v1.2 pp.6-7, Hirose FH34 pp.2-5. Front view, bends parallel to X, no twist.')
    print('panel  J2   board X mm   net')
    for i,p in enumerate(sorted(pins,key=lambda p:p.GetPosition().x)):
        panel = 20-i
        x,y = k.ToMM(p.GetPosition())
        if not math.isclose(x, m.LCD_TAIL_X + (i-9.5)*.50, abs_tol=.001) or not math.isclose(y,50.03):
            raise ValueError(('contact position',panel,x,y))
        net = p.GetNetname().split('/')[-1]
        if net.startswith('unconnected-'):
            net = '-'
        if (int(p.GetNumber()),net)!=(i+1,PANEL[panel-1]):
            raise ValueError((panel,p.GetNumber(),net))
        print(f'{panel:5} {p.GetNumber():>3} {x:11.2f}   {net}')
    print('PASS 20/20. Nominal centre 37.31 mm and 0.50 mm pitch. Check delivered tail, contact side, fold and latch before power.')


if __name__ == '__main__':
    check()
