"""python3 embed.py ROUTES.json: writes the routes into tools/crit/p4.py as ROUTED (replacing the old literal)."""
import json, pathlib, sys
p4 = pathlib.Path(__file__).resolve().parents[3] / "tools/crit/p4.py"
r = json.load(open(sys.argv[1]))
lines = ["ROUTED = {"]
for name in r:
    v = r[name]
    if "fail" in v:
        raise SystemExit(f"{name} failed: {v['fail']}")
    tr = ", ".join("(%r, %r, %g, %s)" % (n, l, w, "[" + ", ".join("(%g, %g)" % tuple(q) for q in pts) + "]") for n, l, w, pts in v["tracks"])
    vi = ", ".join("(%r, %g, %g)" % (n, x, y) for n, x, y in v["vias"])
    lines.append(f'    "{name}": {{"tracks": [{tr}],\n             "vias": [{vi}]}},')
lines.append("}")
text = p4.read_text()
a = text.index("ROUTED = {")
b = text.index("\n}\n", a) + 3 if "ROUTED = {}" not in text else a + len("ROUTED = {}\n")
p4.write_text(text[:a] + "\n".join(lines) + "\n" + text[b:])
print("embedded", len(r), "routes")
