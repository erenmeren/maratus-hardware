#!/usr/bin/env python3
"""Inject faults into disposable Rev D boards. Never edit the release board."""
from pathlib import Path
import subprocess
import sys
import tempfile
import pcbnew

TOOLS = Path(__file__).resolve().parent
PCB = TOOLS.parent / 'hardware/core/maratus-core.kicad_pcb'


def longest(board, net, layer=None, min_width=0):
    return max((t for t in board.GetTracks() if t.GetNetname() == net
                and t.GetClass() == 'PCB_TRACK' and t.GetWidth() >= min_width
                and (layer is None or t.GetLayer() == layer)),
               key=lambda t: t.GetLength())


def reject(board, required):
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder)/'broken.kicad_pcb'
        if not pcbnew.SaveBoard(str(copy), board):
            raise RuntimeError('Cannot save temporary layout')
        run = subprocess.run([sys.executable, str(TOOLS/'check_layout.py'), str(copy),
                              '--only', 'decoupling'], text=True, capture_output=True)
        failures = [line.split() for line in run.stdout.splitlines() if line.startswith('FAIL')]
        if run.returncode != 1 or not required <= {tuple(t[1:3]) for t in failures}:
            raise RuntimeError((required, failures, run.stderr[-500:]))
        return run.stdout


def main():
    board = pcbnew.LoadBoard(str(PCB))
    board.Delete(longest(board, 'VDD_MIPI'))
    board.FindFootprintByReference('C231').SetReference('C9231')
    board.FindFootprintByReference('C248').SetReference('C9248')
    for layer in (pcbnew.B_Cu, pcbnew.In2_Cu):
        board.Delete(longest(board, 'VDD_FLASH', layer, pcbnew.FromMM(1.0)))
    reject(board, {('V5','U1.91'),('V8','VDD_MIPI'),('V5','U1.75'),('V8','VDD_FLASH')})
    print('PASS missing C231/C248 and open MIPI/FLASH supplies were rejected.')

    # The populated bulk capacitor still has plane access after the F.Cu link breaks.
    board = pcbnew.LoadBoard(str(PCB))
    power = board.FindFootprintByReference('C248').FindPadByNumber('1')
    branch, = (t for t in board.GetTracks() if t.GetNetname() == '3V3'
               and t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcbnew.F_Cu
               and any(power.HitTest(p) for p in (t.GetStart(), t.GetEnd())))
    board.Delete(branch)
    reject(board, {('V5','U1.75')})
    print('PASS C248 connected only through the plane was rejected.')

    # A remaining branch preserves end-to-end connectivity. Check the failing layer too.
    for layer in (pcbnew.B_Cu, pcbnew.In2_Cu):
        for fault in ('open', 'narrow'):
            board = pcbnew.LoadBoard(str(PCB))
            track = longest(board, 'VDD_FLASH', layer, pcbnew.FromMM(1.0))
            if fault == 'open':
                board.Delete(track)
            else:
                track.SetWidth(pcbnew.FromMM(0.30))
            text = reject(board, {('V8a','VDD_FLASH'),('V8','VDD_FLASH')})
            name = board.GetLayerName(layer)
            if not any(line.startswith('FAIL') and f'VDD_FLASH {name}:' in line for line in text.splitlines()):
                raise RuntimeError(f'Failed to localise {fault} to {name}')
            print(f'PASS {fault} FLASH branch on {name} rejected with other branch intact.')


if __name__ == '__main__':
    main()
