#!/usr/bin/env python3
"""Placement files for JLCPCB: KiCad's angles and centres turned into those of JLCPCB's part library.

hardware/inputs/jlcpcb-rotation.csv has, per JLCPCB part number, the angle to add (counter-clockwise) and the move of the centre
in the part's own frame (KiCad's angle 0, y up), read from JLCPCB's assembly preview. Every part with a pin 1 or a pole needs a
line, also with 0 0 0: a part that has been exchanged stops here until it has been looked at in the preview.
usage: jlc_rotation.py CPL.csv BOM.csv OUT.csv        (tools/reve_cam.py calls it for the five-set archive)"""
import csv
import math
import pathlib
import re
import sys

TABLE = pathlib.Path(__file__).resolve().parents[1] / "hardware/inputs/jlcpcb-rotation.csv"
POLARIZED = re.compile(r"(U|J|D|Q|Y|LS)\d+K?|C104K")


def convert(cpl, bom, out):
    table = {r["JLCPCB part"]: r for r in csv.DictReader(TABLE.open())}
    part = {ref: r["LCSC Part #"] for r in csv.DictReader(bom.open()) for ref in r["Designator"].split(",")}
    rows, turned, moved = list(csv.DictReader(cpl.open())), 0, 0
    for r in rows:
        ref, known = r["Designator"], table.get(part[r["Designator"]])
        if known is None:
            if POLARIZED.fullmatch(ref):
                raise SystemExit(f"FAIL {ref} ({part[ref]}) has no line in {TABLE.name}: look at it in JLCPCB's preview first")
            continue
        assert r["Layer"] == "top", (ref, "the back is not converted")
        a, turn = float(r["Rotation"]), float(known["Turn deg"])
        x, y = float(known["Move X mm"]), float(known["Move Y mm"])
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        r["Mid X"] = f"{float(r['Mid X']) + x * c - y * s:.6f}"
        r["Mid Y"] = f"{float(r['Mid Y']) + x * s + y * c:.6f}"
        r["Rotation"] = f"{(a + turn) % 360:.6f}"
        turned, moved = turned + (turn != 0), moved + (x != 0 or y != 0)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows(rows)
    print(f"{out.name}: {len(rows)} placements, {turned} turned and {moved} moved for JLCPCB's library.")


if __name__ == "__main__":
    convert(*map(pathlib.Path, sys.argv[1:4]))
