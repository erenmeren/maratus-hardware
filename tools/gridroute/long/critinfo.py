"""python3 critinfo.py BOARD OUT.json: critical.ZONES, NO_B, NO_F, NO_TRACK, NO_VIA after critical.build() with the pads
of BOARD, and the P4's courtyard (CHIP)."""
import json, pathlib, sys
ROOT = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "tools" / "critical.py").exists())
sys.path.insert(0, str(ROOT / "tools"))
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); MM = pcbnew.ToMM
P = {(fp.GetReference(), p.GetNumber()): (MM(p.GetPosition().x), MM(p.GetPosition().y)) for fp in b.GetFootprints() for p in fp.Pads()}
import critical
critical.build(lambda r, n: P[(r, str(n))])
bb = b.FindFootprintByReference("U1").GetCourtyard(pcbnew.F_CrtYd).BBox()
out = {"ZONES": critical.ZONES, "NO_B": critical.NO_B, "NO_F": critical.NO_F, "NO_TRACK": critical.NO_TRACK,
       "NO_VIA": critical.NO_VIA, "CHIP": [MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom())]}
json.dump(out, open(sys.argv[2], "w"))
for k, v in out.items():
    print(k, len(v) if k != "CHIP" else v)
