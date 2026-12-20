#!/usr/bin/env python3
"""The Core board on one A4 sheet at 1:1, to print and lay the real parts on (a wrong footprint shows at once).

  python3 tools/print_1to1.py [OUT.pdf]      (default out/maratus-core-1to1.pdf; needs kicad-cli and rsvg-convert)

Left the part side, right the back seen from the back: part outlines with every pad's outline and number
(KiCad's fab layers with the pads sketched in). No text of its own (owner, 2026-12-05: ink): check the
printer's scale on the board outline, whose size this script prints."""
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PCB = ROOT / "hardware" / "core" / "maratus-core.kicad_pcb"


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
    s = [drawing.replace("<svg", f'<svg x="{x}" y="15"', 1) for x, drawing in ((15, front), (210 - 15 - w, back))]
    sheet = tmp / "sheet.svg"
    sheet.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" '
                     'font-family="DejaVu Sans, Arial, sans-serif">' + "".join(s) + "</svg>")
    subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(out), str(sheet)], check=True)
    print(out, f"(board outline {w:.1f} x {h:.1f} mm at 100 %)")


if __name__ == "__main__":
    main()
