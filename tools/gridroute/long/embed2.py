"""python3 embed2.py BOARD ROUTES.json [ROUTES2.json ...] --place PLACE.json --out OUT.py

Writes the group module long: long_head.py (docstring, the hand-drawn part, build()) with PLACE from PLACE.json
({ref: [x, y, rotation]}), then ENDS (the pads of a route's own net that one of its track ends or vias lies in, with the
pad centres on BOARD) and ROUTED (job name -> tracks and vias) from the grid router's ROUTES files (failed jobs left
out)."""
import json
import math
import pathlib
import sys

import pcbnew

MM = pcbnew.ToMM
HERE = pathlib.Path(__file__).resolve().parent
args = sys.argv[1:]
place = json.load(open(args[args.index("--place") + 1]))
out = pathlib.Path(args[args.index("--out") + 1])
files = [a for a in args[1:args.index("--place")]]
b = pcbnew.LoadBoard(args[0])
R = {}
for f in files:
    for k, v in json.load(open(f)).items():
        if "fail" not in v:
            assert k not in R, f"route {k} twice"
            R[k] = v
LAY = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
pads = [(fp.GetReference(), p.GetNumber(), p) for fp in b.GetFootprints() for p in fp.Pads()]
ends = {}
for v in R.values():
    pts = [(net, lay, tuple(q)) for net, lay, w, tr in v["tracks"] for q in (tr[0], tr[-1])]
    pts += [(net, lay, (x, y)) for net, x, y in v["vias"] for lay in LAY]
    for net, lay, q in pts:
        for ref, num, p in pads:
            if p.GetNetname() == net and p.IsOnLayer(LAY[lay]) and p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(q[0]), pcbnew.FromMM(q[1]))):
                ends[(ref, num)] = (round(MM(p.GetPosition().x), 4), round(MM(p.GetPosition().y), 4))
head = (HERE / "long_head.py").read_text()
# the hand-made vias in pad 1 of C240..C243: only where a B.Cu track of the net starts in that pad
ADC = {"C240": "/ACC_ID_ADC", "C241": "/VSYS_SENSE", "C242": "/USBC_CC1_SENSE", "C243": "/USBC_CC2_SENSE"}
centre = {ref: (MM(p.GetPosition().x), MM(p.GetPosition().y)) for ref, num, p in pads if ref in ADC and num == "1"}
down = {c: net for c, net in ADC.items()
        if any(n == net and lay == "B.Cu" and min(math.dist(q, centre[c]) for q in (tr[0], tr[-1])) < 0.2     # inside the via
               for v in R.values() for n, lay, w, tr in v["tracks"])}
head = head.replace("@ADC@", ", ".join(f'"{c}": "{net}"' for c, net in down.items()))
rows = []
refs = sorted(place, key=lambda r: (r.rstrip("0123456789"), int(r[len(r.rstrip("0123456789")):])))
line = "   "
for r in refs:
    x, y, rot = place[r]
    item = f' "{r}": ({x:g}, {y:g}, {rot:g}),'
    if len(line) + len(item) > 118:
        rows.append(line)
        line = "   "
    line += item
rows.append(line)
text = [head.replace("@PLACE@", "\n".join(rows)).rstrip(), "", "",
        "# pads the routes end in, with the centre they were drawn to", "ENDS = {"]
text += [f'    ("{r}", "{n}"): ({x:g}, {y:g}),' for (r, n), (x, y) in sorted(ends.items())]
text += ["}", "", "# job name (net#k: k-th missing connection of the net when the router ran) -> tracks (net, layer, width, points)",
         "# and vias (net, x, y)", "ROUTED = {"]
for name, v in R.items():
    tr = ", ".join("(%r, %r, %g, %s)" % (n, l, w, "[" + ", ".join("(%g, %g)" % tuple(q) for q in pts) + "]") for n, l, w, pts in v["tracks"])
    vi = ", ".join("(%r, %g, %g)" % (n, x, y) for n, x, y in v["vias"])
    text.append(f'    "{name}": {{"tracks": [{tr}],\n        "vias": [{vi}]}},')
text.append("}")
out.write_text("\n".join(text) + "\n")
print("wrote", out, len(R), "routes,", len(ends), "ends,", len(place), "parts in PLACE; vias in the pads of", sorted(down) or "none")
