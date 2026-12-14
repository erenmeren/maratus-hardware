#!/usr/bin/env python3
"""Test sheet for the heat test with a dummy board: what to build, how to run it, what to write down.

  python3 tools/heat_test_sheet.py [OUT.pdf]      (default out/maratus-heat-test.pdf; needs rsvg-convert)

A4, to print and fill in at the bench. The board's size and holes come from tools/mech.py and the expected
temperatures from the housing estimate of tools/check_thermal.py, so the sheet cannot disagree with them.
The dummy board: 20 resistors of 220 ohm in two groups of ten in parallel (22 ohm each) on 5 V, so that the
power is known from the voltage alone; the product's heat is 1.45 W on the board and 1.05 W in the panel
(reports/thermal.rpt), the test puts all of it on the board."""
import datetime
import pathlib
import subprocess
import sys
import textwrap

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_thermal  # noqa: E402
import mech  # noqa: E402

# The owner's heat test (started 2026-12-01) runs in the body printed then, with four corner bosses; since 2026-12-12
# tools/mech.py has five holes and H2 7 mm lower.
HOLES_0 = [(3.5, 3.5), (mech.PCB_W - 3.5, 3.5), (3.5, mech.PCB_H - 3.5), (mech.PCB_W - 3.5, mech.PCB_H - 3.5)]

ROOT = pathlib.Path(__file__).resolve().parent.parent
R_EACH, PER_GROUP, VOLTS = 220.0, 10, 5.0
R_GROUP = R_EACH / PER_GROUP
STOP_C = 55                                     # a PLA body softens near 60 C
COLS, ROWS = (9, 23, 37, 51, 65), (12, 28, 44, 60)     # resistor centres on the board, mm
F = 3.0                                         # text height, mm
PITCH = 4.1


def main():
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "out" / "maratus-heat-test.pdf")
    steps = [(n * VOLTS ** 2 / R_GROUP, check_thermal.housing(n * VOLTS ** 2 / R_GROUP, 0.0)) for n in (1, 2)]
    product = check_thermal.housing(sum(w for w, _ in check_thermal.POWER.values()))
    groups = [["A" if (i + j) % 2 == 0 else "B" for i in range(len(COLS))] for j in range(len(ROWS))]
    assert sum(row.count("A") for row in groups) == sum(row.count("B") for row in groups) == PER_GROUP
    s = []

    def text(x, y, t, size=F, bold=False, anchor="start"):
        s.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}"' + (' font-weight="bold"' if bold else "") + f'>{t}</text>')

    def block(x, y, title, items, width=66, numbered=False):
        text(x, y, title, bold=True)
        y += PITCH
        for k, item in enumerate(items, 1):
            lines = textwrap.wrap(item, width)
            text(x, y, f"{k}." if numbered else "-")
            for line in lines:
                text(x + 4, y, line)
                y += PITCH
        return y + 1.5

    text(12, 14, "Maratus Core: heat test with a dummy board", 5, True)
    text(12, 20, f"What the closed body does with the Core's heat, measured before a board exists. tools/heat_test_sheet.py, {datetime.date.today()}.", 2.6)
    y = block(12, 28, "Why", [
        f"The estimate (tools/check_thermal.py) puts the board about {product[0]:.0f} K over the room and the front glass {product[3]:.0f} K. "
        "It rests on assumed material values. This test puts a known power into the printed body and measures."])
    y = block(12, y, "You need", [
        "the printed lens body with a panel fitted (the panel is not connected)",
        f"perfboard or stripboard cut to {mech.PCB_W:g} x {mech.PCB_H:g} mm, four {mech.HOLE_D} mm holes {HOLES_0[0][0]} mm from the edges",
        f"{2 * PER_GROUP} resistors of {R_EACH:g} ohm, 0.5 or 0.6 W, metal film",
        "a 5 V USB supply with a cut USB cable, or a bench supply",
        "a multimeter, or a USB power meter that shows volts and amperes",
        "a thermometer with thin wire probes (thermocouple type K), 2 to 4 channels, and tape"])
    y = block(12, y, "Build", [
        f"Solder the resistors flat on the board as drawn: {PER_GROUP} in group A and {PER_GROUP} in group B. One end of every resistor goes "
        f"to ground; the other ends of a group go to that group's wire. Each group is {R_GROUP:g} ohm.",
        "Three thin wires leave the board: ground, A and B. Lead them out through the USB-C opening.",
        "Tape probe T4 to the middle of the board between two resistors, not touching one. Tape T5 to the panel's back if a channel is free.",
        "Screw the board on the body's four bosses, resistors towards the panel. Fit the panel and close the body as it will be used.",
        "Tape over the contact window and the nut hole in the rear face and over the rest of the USB-C opening.",
        "Tape T2 to the middle of the front glass and T3 to the middle of the rear face. T1 hangs in the room's air, 30 cm away, out of the sun."],
        numbered=True)
    y = block(12, y, "Run", [
        "Stand the body as on a Dock: leaning back about 20 degrees, rear face free, no draught, no sun.",
        "Write down all temperatures with the power off.",
        f"Step 1: 5 V on group A only, about {steps[0][0]:.2f} W. Measure the volts at the wires: power = V x V / {R_GROUP:g}.",
        "Write a line every 10 minutes. It is steady when no probe moves more than 0.3 K in 10 minutes, after about 60 to 90 minutes.",
        f"Step 2: 5 V on A and B, about {steps[1][0]:.2f} W. The same again."], numbered=True)
    y = block(12, y, "Stop", [
        f"Switch off if T4 passes {STOP_C} C (a PLA body softens near 60 C) or if anything smells or bends. Step 1 alone is enough."])

    # the dummy board, 1 : 1, seen from the resistor side
    bx, by = 124, 30
    text(bx, by - 3, "Dummy board, 1 : 1, resistor side", bold=True)
    s.append(f'<rect x="{bx}" y="{by}" width="{mech.PCB_W}" height="{mech.PCB_H}" rx="{mech.PCB_R}" fill="none" stroke="black" stroke-width="0.3"/>')
    for hx, hy in HOLES_0:
        s.append(f'<circle cx="{bx + hx}" cy="{by + hy}" r="{mech.HOLE_D / 2}" fill="none" stroke="black" stroke-width="0.25"/>')
    for j, ry in enumerate(ROWS):
        for i, rx in enumerate(COLS):
            g = groups[j][i]
            s.append(f'<rect x="{bx + rx - 1.3}" y="{by + ry - 3.5}" width="2.6" height="7" fill="{"#bbb" if g == "A" else "white"}" stroke="black" stroke-width="0.25"/>')
            text(bx + rx + 2.4, by + ry + 1, g, 2.8)
    text(bx + mech.PCB_W / 2, by + mech.PCB_H + 4.5, f"{mech.PCB_W:g} mm", anchor="middle")
    text(bx + mech.PCB_W + 1.5, by + mech.PCB_H / 2, f"{mech.PCB_H:g}", 2.8)
    y2 = by + mech.PCB_H + 11
    for line in textwrap.wrap("Grey: group A, white: group B. T4 in the middle. The pattern spreads each group's heat over the whole board.", 46):
        text(bx, y2, line, 2.8)
        y2 += 3.8
    y2 += 3
    text(bx, y2, "Expected rise over the room (estimate), K", bold=True)
    y2 += PITCH + 0.5
    for label, k in (("", None), ("T4 board", 0), ("T5 panel back", 1), ("T3 rear face", 2), ("T2 front glass", 3)):
        text(bx, y2, label)
        for n, (watts, temps) in enumerate(steps):
            text(bx + 42 + 18 * n, y2, f"{watts:.2f} W" if k is None else f"{temps[k]:.0f}", bold=k is None, anchor="end")
        y2 += PITCH
    y2 += 2
    for line in textwrap.wrap("In the product 1.05 W of the heat is made in the panel itself; here all of it is on the board. The test checks the "
                              "estimate's method; the estimate then gives the product's figures.", 46):
        text(bx, y2, line, 2.8)
        y2 += 3.8
    y2 += 3
    y2 = block(bx, y2, "Send back", ["the steady line of each step and the volts", "the body's material, and whether a cover lens was fitted",
                                      "anything that was different from this sheet"], width=42)

    # the table to fill in
    ty = max(y, y2) + 2
    cols = [("step", 12), ("minutes", 16), ("volts", 16), ("amperes", 18), ("T1 room", 24), ("T2 glass", 24), ("T3 rear", 24), ("T4 board", 24), ("T5 panel", 24)]
    rows = (297 - 10 - ty) // 5.2
    x = 12
    for name, w in cols:
        text(x + 1, ty + 3.6, name, 2.8, True)
        x += w
    for r in range(int(rows) + 1):
        s.append(f'<line x1="12" y1="{ty + 5.2 * r:.1f}" x2="{x}" y2="{ty + 5.2 * r:.1f}" stroke="black" stroke-width="0.2"/>')
    xx = 12
    for name, w in cols + [("", 0)]:
        s.append(f'<line x1="{xx}" y1="{ty}" x2="{xx}" y2="{ty + 5.2 * int(rows):.1f}" stroke="black" stroke-width="0.2"/>')
        xx += w
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" font-family="DejaVu Sans, Arial, sans-serif">'
           '<rect width="210" height="297" fill="white"/>' + "".join(s) + "</svg>")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".svg").write_text(svg)
    subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(out), str(out.with_suffix(".svg"))], check=True)
    out.with_suffix(".svg").unlink()
    print(f"{out}: step 1 {steps[0][0]:.2f} W, step 2 {steps[1][0]:.2f} W; table from y = {ty:.0f} mm with {int(rows) - 1} lines")


if __name__ == "__main__":
    main()
