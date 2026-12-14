"""Print parts to try the 2 x 10 spring part GC20DA20P-2.54PH-7 against a flat Core rear (owner, 2026-12-05).

Separate from the Core and the Docks: nothing here is read by enclosure.py, dock.py or dock_print.py.
  out/tools/cadenv/bin/python tools/pogo_test_print.py [PRINT_DIR]
writes mechanical/pogo-test/ and, if PRINT_DIR is given, copies the STLs there.

Spring part, owner's caliper figures of 2026-12-05 and its bag label: housing 25.35 x 5.10 x 2.51 mm, 2 x 10 at
2.54 mm, plunger tip 4.56 mm above the housing (label "Height 7.0mm"), 2.34 mm of tail below it. Stroke and force
not yet measured, so the Dock block comes in three compressions P (how far the tips stand above the Dock face,
which is how far they are pressed when the Core face lies on it).

Layout as the Core (design-spec section 12): origin at the contact part's centre, two 10 x 2 mm N42 discs at
x = +-23.5, y = +10.5. Core plate: discs behind a 0.5 mm floor. Dock block: discs open at the face, 0.1 mm under it,
so the discs are 0.6 mm apart docked, as designed.
"""
import pathlib
import shutil
import sys

from build123d import Box, Cylinder, Pos, export_step, export_stl

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "mechanical" / "pogo-test"

HOUSING = (25.35, 5.10, 2.51)      # measured
TIP = 4.56                         # tip above the housing, free
CLEAR = 0.20                       # pocket clearance on each size
MAG = (10.0, 2.0)                  # disc diameter, thickness
MAG_AT = [(-23.5, 10.5), (23.5, 10.5)]
PLATE = (64.0, 32.0, 4.0)          # Core plate, x and y around the origin
PLATE_Y0 = -9.0                    # plate spans y -9 .. 23
RIM, RIM_H = 3.0, 1.5              # Dock block's rim that locates the plate
LEDGE = 1.5                        # under the housing's ends
SLOT_X = 24.4                      # through slot for the tails: 0.48 mm ledge at each end of the housing
COMPRESS = (0.6, 0.9, 1.2)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def disc(x, y, z0, h, d=MAG[0] + 0.2):
    return Pos(x, y, z0 + h / 2) * Cylinder(d / 2, h)


def core_plate():
    """Face (z = 0) lies on the Dock; print it face down. Stick copper tape on the pad field for a continuity test."""
    w, h, t = PLATE
    part = box(-w / 2, w / 2, PLATE_Y0, PLATE_Y0 + h, 0, t)
    for x, y in MAG_AT:
        part -= disc(x, y, 0.5, t)                 # pocket from the back, 0.5 mm floor
    return part


def dock_block(p):
    """Face at z = top - RIM_H; housing in a pocket from the face, tips stand p above the face."""
    w, h, _ = PLATE
    depth = HOUSING[2] + TIP - p                   # face to the pocket's floor
    face = depth + LEDGE
    top = face + RIM_H
    x0, x1, y0, y1 = -w / 2 - CLEAR - RIM, w / 2 + CLEAR + RIM, PLATE_Y0 - CLEAR - RIM, PLATE_Y0 + h + CLEAR + RIM
    part = box(x0, x1, y0, y1, 0, top)
    part -= box(-w / 2 - CLEAR, w / 2 + CLEAR, PLATE_Y0 - CLEAR, PLATE_Y0 + h + CLEAR, face, top + 1)
    part -= box(-8, 8, y0 - 1, PLATE_Y0, face, top + 1)                     # finger notch to lift the plate
    hx, hy = HOUSING[0] / 2 + CLEAR, HOUSING[1] / 2 + CLEAR
    part -= box(-hx, hx, -hy, hy, face - depth, face + 1)                     # housing pocket
    part -= box(-SLOT_X / 2, SLOT_X / 2, -hy, hy, -1, face)                  # tails, open at the back for wires
    for x, y in MAG_AT:
        part -= disc(x, y, face - MAG[1] - 0.1, MAG[1] + 2)                  # disc top 0.1 mm under the face
    for i in range(round(p / 0.3) - 1):                                      # 1, 2 or 3 dots on the rim: P 0.6, 0.9, 1.2
        part -= Pos(x1 - RIM / 2, y1 - 6 - 3 * i, top - 0.3) * Cylinder(0.75, 1)
    assert face - depth >= LEDGE - 1e-9 and face - MAG[1] - 0.1 > 0
    return part, face, top


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    parts = {"core-plate": core_plate()}
    for p in COMPRESS:
        part, face, top = dock_block(p)
        parts[f"dock-block-P{p:.1f}"] = part
        print(f"dock-block-P{p:.1f}: face at {face:.2f} mm, rim top {top:.2f} mm, tips {p:.1f} mm above the face")
    for name, part in parts.items():
        export_stl(part, str(OUT / f"{name}.stl"), tolerance=0.02, angular_tolerance=0.2)
        export_step(part, str(OUT / f"{name}.step"))
        bb = part.bounding_box()
        print(f"{name}: {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f} mm, volume {part.volume:.0f} mm3")
    if len(sys.argv) > 1:
        dst = pathlib.Path(sys.argv[1]).expanduser()
        dst.mkdir(parents=True, exist_ok=True)
        for f in OUT.glob("*.stl"):
            shutil.copy2(f, dst / f.name)
        print("copied to", dst)


if __name__ == "__main__":
    main()
