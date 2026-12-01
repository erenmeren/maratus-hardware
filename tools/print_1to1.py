#!/usr/bin/env python3
"""The Core board on one A4 sheet at 1:1, to print and lay the real parts on (a wrong footprint shows at once).

  python3 tools/print_1to1.py [OUT.pdf]      (default out/maratus-core-1to1.pdf; needs kicad-cli and rsvg-convert)

Left the part side, right the back seen from the back: part outlines with every pad's outline and number
(KiCad's fab layers with the pads sketched in). The ruler proves the printer's scale."""
import pathlib
import re
import subprocess
import sys

import pcbnew

ROOT = pathlib.Path(__file__).resolve().parent.parent
PCB = ROOT / "hardware" / "core" / "maratus-core.kicad_pcb"
SKIP = ("Resistor_SMD", "Capacitor_SMD", "TestPoint", "MountingHole", "Symbol")     # not worth laying a part on
F = 2.6                                                                            # text height, mm


def side(tmp, name, layers, mirror):
    """Plots one side at board size. Returns (the drawing as SVG text without its header, width, height) in mm."""
    f = tmp / f"{name}.svg"
    subprocess.run(["kicad-cli", "pcb", "export", "svg", "--mode-single", "--page-size-mode", "2", "--exclude-drawing-sheet",
                    "--sketch-pads-on-fab-layers", "--black-and-white", "-l", layers, "-o", str(f), str(PCB)] + (["--mirror"] if mirror else []),
                   check=True, capture_output=True)
    text = f.read_text()
    size = re.search(r'width="([\d.]+)mm" height="([\d.]+)mm" (viewBox="[\d.]+ [\d.]+ ([\d.]+) ([\d.]+)")', text)
    w, h, vw, vh = (float(size.group(i)) for i in (1, 2, 4, 5))
    assert (w, h) == (vw, vh), "KiCad's SVG is not 1 unit per mm any more: the sheet would not be 1:1"
    # drawn into the sheet as vectors (a linked picture comes out as a blurred bitmap), sized in the sheet's own mm
    return text[text.index("<svg"):].replace(size.group(0), f'width="{w}" height="{h}" {size.group(3)}', 1), w, h


def main():
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "out" / "maratus-core-1to1.pdf")
    tmp = out.parent / "print-1to1"
    tmp.mkdir(parents=True, exist_ok=True)
    front, w, h = side(tmp, "front", "F.Fab,Edge.Cuts", False)
    back, _, _ = side(tmp, "back", "B.Fab,Edge.Cuts", True)
    parts = sorted((f.GetReference(), f.GetValue(), str(f.GetFPID().GetLibItemName()), "back" if f.IsFlipped() else "front")
                   for f in pcbnew.LoadBoard(str(PCB)).GetFootprints() if str(f.GetFPID().GetLibNickname()) not in SKIP)
    s = [f'<text x="15" y="16" font-size="5" font-weight="bold">Maratus Core board, scale 1:1</text>',
         f'<text x="15" y="23" font-size="{F}">Print at 100 % ("actual size", not "fit to page"). Then measure: the ruler must be 100.0 mm,'
         f' the outline {w:.1f} x {h:.1f} mm.</text>',
         f'<text x="15" y="27" font-size="{F}">Lay each part on its pads: every pad under a lead, pin 1 where the number says, no body over a neighbour.</text>',
         '<path d="M15 34h100" stroke="black" stroke-width="0.15"/>']
    s += [f'<path d="M{15 + x} 34v{-3 if x % 50 == 0 else -2 if x % 10 == 0 else -1}" stroke="black" stroke-width="0.15"/>' for x in range(101)]
    s += [f'<text x="{15 + x}" y="38" font-size="{F}" text-anchor="middle">{x}</text>' for x in (0, 50, 100)]
    for x, drawing, title in ((15, front, "Part side"), (210 - 15 - w, back, "Back, seen from the back")):
        s.append(f'<text x="{x}" y="48" font-size="{F}" font-weight="bold">{title}</text>')
        s.append(drawing.replace("<svg", f'<svg x="{x}" y="50"', 1))
    y = 50 + h + 8
    s.append(f'<text x="15" y="{y}" font-size="{F}" font-weight="bold">Parts worth laying on (resistors, capacitors and test pads left out)</text>')
    for i, (ref, value, fp, where) in enumerate(parts):
        s.append(f'<text x="15" y="{y + 4 + 3.4 * i}" font-size="2.1">{ref}  {value}  ({fp}, {where})</text>')
    assert y + 4 + 3.4 * len(parts) < 290, "the part list runs off the sheet"
    sheet = tmp / "sheet.svg"
    sheet.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" '
                     'font-family="DejaVu Sans, Arial, sans-serif">' + "".join(s) + "</svg>")
    subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(out), str(sheet)], check=True)
    print(out)


if __name__ == "__main__":
    main()
