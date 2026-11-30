"""python3 critinfo.py BOARD: critical.ZONES, NO_B, NO_F after critical.build() with the pads of BOARD."""
import sys, json
sys.path.insert(0, "../../../tools")
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); MM = pcbnew.ToMM
P = {(fp.GetReference(), p.GetNumber()): (MM(p.GetPosition().x), MM(p.GetPosition().y)) for fp in b.GetFootprints() for p in fp.Pads()}
import critical
critical.build(lambda r, n: P[(r, str(n))])
json.dump({"ZONES": critical.ZONES, "NO_B": critical.NO_B, "NO_F": critical.NO_F}, open(sys.argv[2], "w"))
for z in critical.ZONES: print("Z", z)
for z in critical.NO_B: print("NO_B", z)
for z in critical.NO_F: print("NO_F", z)
