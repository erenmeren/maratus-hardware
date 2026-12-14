"""Print parts to try the Core's single rear contacts against two Dock spring pins (owner, 2026-12-12; design-spec
section 7). Separate from the Core and the Docks: nothing here is read by enclosure.py, dock.py or dock_print.py.
  out/tools/cadenv/bin/python tools/contact_test_print.py [PRINT_DIR]
writes mechanical/contact-test/ and, if PRINT_DIR is given, copies the STLs there.

Parts, from Mill-Max's data sheets in docs/reference/:
- Core: 1942-0-00-15-00-00-03-0 flat target (face 1.78 mm, 0.76 high; knurl 1.47; body 1.35; face to the end of the
  body 4.19). The plate holds 20 of them as the Core does, 2 x 10 at 3.0 mm, rows 3.0 mm apart, faces 0.10 mm behind
  the plate's face, each in a 2.1 mm hole. Plastic replaces the board here: the knurl is pressed into a 1.40 mm hole
  (with a soldering iron on the face, as a heat insert, until the flange sits on its step). Tails stand out at the back
  for a meter's probe.
- Dock, one block per candidate spring pin (the rim's dots: 1 to 4 in this order):
  KH  Kinghelm KH-204065-DZ, LCSC C530676 (docs/reference/kinghelm_KH-204065-DZ.pdf): SMD, base 2.00 mm x 0.50,
      body 1.50, plunger 0.90, 6.50 mm free, over 70 gf at its working point, 10,000 cycles. Stroke not given.
  BW  BAT WIRELESS BWCD-L5.0W2.0H2.5, LCSC C2826549 (docs/reference/batwireless_BWCD-L5.0W2.0H2.5.pdf): SMD, flange
      2.00 mm, body 1.50, plunger 0.90, 5.0 mm free, 75 +/- 20 g at its working height, 10,000 cycles. Stroke not given.
  0908 and 0985  Mill-Max 0908-0-15-20-75-14-11-0 (plunger 1.067 mm, 6.477 mm from the flange's underside to the tip)
      and 0985-0-15-20-71-14-11-0 (plunger 0.483 mm, 6.274 mm); both 1.397 mm stroke, 0.711 rated, 60 g at mid-stroke.
  A pin drops into its pocket from the face and stands on its base or flange. A Mill-Max pin's tail goes through the
  floor into a channel at the back; an SMD pin gets a thin wire soldered to its base first, through the floor's hole.
  The wires, soldered in the channel, also hold the pins. A guide plate (1.5 mm, a 1.7 mm hole per pin) lies on the
  block over the pins and holds them upright by the top of their bodies, as the Dock's top will: a pin soldered a
  little crooked is put straight there. Tips 1.0 mm above the guide plate's face, so a pin is pressed
  0.9 mm when the plate lies in the block; a sheet of paper (about 0.1 mm) under the plate takes 0.1 mm off. The two
  SMD pins' stroke is to be found here: if the plate does not lie flat, add paper.
Magnets as the Core and the Docks: two 10 x 2 mm N42 discs at x = +-23.5, y = +10.5 from the field's centre, behind a
0.5 mm skin in the plate, 0.1 mm under the face in the block.
"""
import pathlib
import shutil
import sys

from build123d import Box, Cylinder, Pos, export_step, export_stl

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "mechanical" / "contact-test"

PITCH, ROWS = 3.0, 3.0
FIELD = [((i - 4.5) * PITCH, dy) for dy in (-ROWS / 2, ROWS / 2) for i in range(10)]
FACE_D, FACE_H, BODY_L, RECESS = 1.78, 0.76, 4.19, 0.10     # 1942
FLOOR_HOLE, KNURL_HOLE = 2.10, 1.40
PINS = {   # name: free height above the seat, base or flange diameter, tail or wire hole diameter, tail length
    "KH": (6.50, 2.00, 0.6, 0.0),
    "BW": (5.00, 2.00, 0.6, 0.0),
    "0908": (6.477, 1.829, 0.432, 1.753),
    "0985": (6.274, 1.092, 0.406, 2.616),
}
P = 1.0                            # tip above the block's face
MAG = (10.0, 2.0)
MAG_AT = [(-23.5, 10.5), (23.5, 10.5)]
PLATE = (64.0, 32.0)
PLATE_Y0 = -9.0                    # plate spans y -9 .. 23
CLEAR, RIM, RIM_H = 0.20, 3.0, 1.5
FLOOR = 0.8                        # block, under the pins' flanges
GUIDE_T, GUIDE_HOLE = 1.5, 1.70    # guide plate over the pins: bodies 1.50 (KH, BW, 0908)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def cyl(x, y, z0, z1, d):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def core_plate():
    """Face at z = 0, lies on the Dock: print it face down."""
    w, h = PLATE
    t = RECESS + BODY_L                                    # the targets' bodies end at the back
    part = box(-w / 2, w / 2, PLATE_Y0, PLATE_Y0 + h, 0, t)
    for x, y in FIELD:
        part -= cyl(x, y, -1, RECESS + FACE_H, FLOOR_HOLE)  # the flange stops on this step
        part -= cyl(x, y, 0, t + 1, KNURL_HOLE)
    for x, y in MAG_AT:
        part -= cyl(x, y, 0.5, t + 1, MAG[0] + 0.2)        # from the back, 0.5 mm skin
    return part, t


def dock_block(name):
    height, flange, tail_d, tail_l = PINS[name]
    seat = max(tail_l + 0.2, FLOOR + 1.0)                  # tails end 0.2 mm above the table
    face = seat + height - P                               # the guide plate's face, on which the Core plate lies
    under = face - GUIDE_T                                 # the block's face, under the guide plate
    top = face + RIM_H
    w, h = PLATE
    x0, x1, y0, y1 = -w / 2 - CLEAR - RIM, w / 2 + CLEAR + RIM, PLATE_Y0 - CLEAR - RIM, PLATE_Y0 + h + CLEAR + RIM
    part = box(x0, x1, y0, y1, 0, top)
    part -= box(-w / 2 - CLEAR, w / 2 + CLEAR, PLATE_Y0 - CLEAR, PLATE_Y0 + h + CLEAR, under, top + 1)
    part -= box(-8, 8, y0 - 1, PLATE_Y0, under, top + 1)                       # finger notch to lift the plates
    part -= box(-16.5, 16.5, -4.5, 4.5, -1, seat - FLOOR)                       # channel at the back for wires
    for x, y in FIELD:
        part -= cyl(x, y, seat, under + 1, flange + 0.3)
        part -= cyl(x, y, seat - FLOOR - 1, seat + 0.01, tail_d + 0.4)
    for x, y in MAG_AT:
        part -= cyl(x, y, face - MAG[1] - 0.1, under + 1, MAG[0] + 0.2)         # disc top 0.1 mm under the face
    for i in range(list(PINS).index(name) + 1):                                 # dots on the rim: 1 to 4, as PINS
        part -= cyl(x1 - RIM / 2, y1 - 6 - 3 * i, top - 0.3, top + 1, 1.5)
    assert seat - FLOOR > 0.5 and face - MAG[1] - 0.1 > seat
    return part, seat, face, top


def guide_plate():
    """Lies on a Dock block under the Core plate; the discs, standing out of the block, pass through it."""
    w, h = PLATE
    part = box(-w / 2, w / 2, PLATE_Y0, PLATE_Y0 + h, 0, GUIDE_T)
    for x, y in FIELD:
        part -= cyl(x, y, -1, GUIDE_T + 1, GUIDE_HOLE)
    for x, y in MAG_AT:
        part -= cyl(x, y, -1, GUIDE_T + 1, MAG[0] + 0.4)
    return part


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plate, t = core_plate()
    parts = {"core-plate": plate, "guide-plate": guide_plate()}
    print(f"core-plate: {t:.2f} mm thick, 20 targets, faces {RECESS:.2f} mm behind its face")
    for name in PINS:
        part, seat, face, top = dock_block(name)
        parts[f"dock-block-{name}"] = part
        print(f"dock-block-{name}: flanges at {seat:.2f} mm, face at {face:.2f} mm, rim top {top:.2f} mm, "
              f"tips {P:.1f} mm above the guide plate, pressed {P - RECESS:.1f} mm with the Core plate in")
    for name, part in parts.items():
        export_stl(part, str(OUT / f"{name}.stl"), tolerance=0.01, angular_tolerance=0.1)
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
