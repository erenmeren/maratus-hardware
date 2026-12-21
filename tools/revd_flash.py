#!/usr/bin/env python3
"""Estimate separate DC feed resistances from U1.71 to U1.30 and U3.8.

Use system pcbnew for extraction and the same sparse solver as check_power.
One normalised load at a time. No load current or voltage limit is assumed.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import check_power as dc


def solve():
    board = json.load(sys.stdin)
    print("VDD_FLASH copper at 20 C. PCB SHA256", board['sha256'])
    print(f"Grid model, nominal stack, conductivity {dc.SIGMA:g} S/m, assumed wall {dc.PLATING:g} mm.")
    print("Unit current is a numerical normalisation. Package, LDO, return path and transients excluded.")
    for sink in ('U1.30', 'U3.8'):
        for step in (0.025, 0.0125):
            result = dc.solve(board['net'], ['U1.71'], {sink: 1.0}, h=step)
            if 'error' in result or result['open'] or sink not in result['sinks']:
                raise RuntimeError(f"Cannot solve {sink}: {result.get('error') or result.get('open')}")
            resistance = result['sinks'][sink]['drop_mV']
            if not math.isfinite(resistance) or resistance <= 0:
                raise RuntimeError((sink, resistance))
            print(f"U1.71 to {sink} at {step:g} mm grid, {resistance:.3f} mOhm")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", nargs="?", type=Path,
                        default=dc.ROOT / 'hardware/core/maratus-core.kicad_pcb')
    parser.add_argument("--solve", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.solve:
        solve()
        return
    net = dc.extract(args.board, {'VDD_FLASH'})['VDD_FLASH']
    for pad in net['pads']:
        pad['ref'] += '.' + pad['num']
    data = {'net': net, 'sha256': hashlib.sha256(args.board.read_bytes()).hexdigest()}
    subprocess.run([str(dc.SOLVER), __file__, '--solve'], input=json.dumps(data), text=True, check=True)


if __name__ == '__main__':
    main()
