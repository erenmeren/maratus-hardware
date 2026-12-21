#!/usr/bin/env python3
"""Four deliberate faults in a disposable board must bypass the V5 and V8 exceptions."""
from pathlib import Path
import subprocess
import sys
import tempfile
import pcbnew

TOOLS = Path(__file__).resolve().parent


def main():
    board = pcbnew.LoadBoard(str(TOOLS.parent / 'hardware/core/maratus-core.kicad_pcb'))
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder)/'broken.kicad_pcb'
        link = max((t for t in board.GetTracks() if t.GetNetname() == 'VDD_MIPI'
                    and t.GetClass() == 'PCB_TRACK'), key=lambda t: t.GetLength())
        board.Delete(link)
        board.FindFootprintByReference('C231').SetReference('C9231')
        board.FindFootprintByReference('C248').SetReference('C9248')
        board.Delete(max((t for t in board.GetTracks() if t.GetNetname() == 'VDD_FLASH' and t.GetLayer() == pcbnew.B_Cu
                          and t.GetClass() == 'PCB_TRACK'), key=lambda t: t.GetLength()))
        if not pcbnew.SaveBoard(str(copy), board):
            raise RuntimeError('Cannot save temporary layout')
        run = subprocess.run([sys.executable, str(TOOLS/'check_layout.py'), str(copy),
                              '--only', 'decoupling'], text=True, capture_output=True)
        failures = [line.split() for line in run.stdout.splitlines() if line.startswith('FAIL')]
        if run.returncode != 1 or not {('V5','U1.91'),('V8','VDD_MIPI'),('V5','U1.75'),('V8','VDD_FLASH')} <= {tuple(t[1:3]) for t in failures}:
            raise RuntimeError((failures,run.stderr[-500:]))
    print('PASS negative controls. Missing C231/C248 and open MIPI/FLASH supplies were rejected.')


if __name__ == '__main__':
    main()
