#!/usr/bin/env python3
"""Impedance of the Core's three plane rails (3V3, VDD_HP, PHY_3V3) as their capacitors make it, 100 kHz to 200 MHz. A calculation.

Every capacitor from the rail to ground is a series R-L-C taken from Samsung's impedance curve (table MLCC), with what
Samsung's bias curve leaves of its capacitance at the rail's voltage (table BIAS of tools/check_transient.py), plus the
inductance of one via pair from its pads down to the rail's plane. All of them stand in parallel at one point. The
highest impedance in the band, times a load step, is how far the step can move the rail (the target impedance method).

On the pessimistic side: the resistance is the lowest of Samsung's curve (at resonance), so peaks come out higher, and
the inductance is the one at resonance (Samsung's own curve has down to 60 % of it at ten times that frequency).
What it does not know: under 100 kHz the converter's loop decides, not the capacitors (tools/check_transient.py T3);
the track from a capacitor's pad to its via and from the plane to the pin; the planes' own capacitance and spreading
inductance; the C5 module's own capacitors; tolerance, temperature, age. PASS and FAIL compare with data-sheet
figures; INFO has no limit from a data sheet.

P3: the P4's rails fed by tracks (TRACK_FED), seen from each of their P4 pins. Each capacitor counts
with the copper between its pad and the pin, found along the net's tracks and vias (the path of least inductance):
a track is a strip over a plane (Hammerstad's air microstrip, L = Z0 / c), a via a wire against a return via 1 mm off.
Both B.Cu return estimates use the adjacent In6 ground plane in Rev D.
A track on In2.Cu counts as a strip over the nearer of its two
ground planes, which is on the high side. The P4's own return through its exposed pad is the same for every capacitor
and left out. INFO: Espressif gives no current step for these rails.

P4: VDD_HP's highest peak between capacitors in the model above (view 1: every capacitor at one point
with its own via pair) against P2's limit, PASS or FAIL. The limit is the project's (110 mV over an ASSUMED 1.16 A step),
not a data sheet's: Espressif gives none. The four-pin view (each pin with its own capacitors and via) is not modelled.
A board without vias or stack-up gets the capacitor lists only.

Run from the repo root:  python3 tools/check_pdn.py [board.kicad_pcb] [--report FILE]
                         python3 tools/check_pdn.py --samsung PARTNUMBER...     (prints lines for MLCC; needs the network)
"""
import argparse
import cmath
import csv
import json
import math
import pathlib
import re
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_power  # noqa: E402  (the current budget)
import check_transient as ct  # noqa: E402  (BIAS, the 3.3 V window, the part numbers)

ROOT = pathlib.Path(__file__).resolve().parent.parent
BAND = (1e5, 2e8)                       # Hz. Above 200 MHz a board capacitor does nothing and the board is no longer one point
MU0 = 4e-7 * math.pi
MOUNT_X = 2.0                           # the pessimistic case: the via pair's inductance doubled, for the tracks not counted
SUPPLY = "In4.Cu"                       # the layer of the 3V3 plane and the VDD_HP area (tools/critical.py SUPPLY)
# Small-signal figures at 0 V and 25 C from Samsung's |Z| and R curves, read 2026-12-01 (CL05A475MP5NRNC 2026-12-14) with --samsung from
# https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=<the part number without its last letter>:
# farads below resonance (median of 1/30 to 1/5 of it), ohms at resonance, resonance in Hz.
MLCC = {"CL05B103KB5NNNC": (9.056e-9, 0.08139, 9.62e7), "CL05B104KO5NNNC": (8.05e-8, 0.02331, 3.27e7),
        "CL05A105KA5NQNC": (7.761e-7, 0.01025, 9.30e6), "CL10A105KB8NNNC": (7.67e-7, 0.01090, 8.25e6),
        "CL10A475KO8NNNC": (3.1e-6, 0.00642, 3.79e6), "CL10A106KP8NNNC": (6.874e-6, 0.00454, 2.35e6),
        "CL21A106KAYNNNE": (7.774e-6, 0.00419, 2.08e6), "CL21A226MAQNNNE": (1.566e-5, 0.00357, 1.37e6),
        "CL05A475MP5NRNC": (2.698e-06, 0.00616, 4.53e+06)}
VDD_HP = (0.99, 1.1)                    # V, lowest and typical: project reference for a P4 HP load step
# The P4's rails fed by tracks and their volts: VDD_FLASH 3.3 V (LDO1, design-spec section 3), VDD_PSRAM 1.8 V (P4 data
# sheet p.35 and p.88 Table 5-2), VDD_MIPI 2.5 V (LDO3, set in firmware: design-spec section 3)
TRACK_FED = {"VDD_FLASH": 3.3, "VDD_PSRAM": 1.8, "VDD_MIPI": 2.5}


def samsung(mpn):
    """The MLCC line of one part from Samsung's page, and how far the R-L-C is from Samsung's |Z| up to 3 x resonance."""
    import urllib.request
    url = "https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=" + mpn[:-1]
    page = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
    graphs, _ = json.JSONDecoder().raw_decode(page[page.index("var datasheetData = ") + 20:])
    part = next(g for g in graphs if g["graphType"] == "|Z|_R")["selectPartsList"][0]
    assert (part["vdc"], part["degC"]) == (0.0, 25.0), "Samsung's curve is no longer at 0 V and 25 C"
    z, r = ({c["graphSubType"]: [(float(p["x"]) * 1e6, float(p["y"])) for p in c["data"]] for c in part["chartList"]}[k] for k in ("|Z|", "R"))
    i = min(range(len(z)), key=lambda k: z[k][1])
    srf, esr = z[i][0], r[i][1]
    c = statistics.median(1 / (2 * math.pi * f * math.sqrt(a * a - b * b)) for (f, a), (_, b) in zip(z, r) if srf / 30 <= f <= srf / 5)
    off = max(abs(abs(cap(f, c, esr, srf)) / a - 1) for f, a in z if BAND[0] <= f <= 3 * srf)
    return f'"{mpn}": ({c:.4g}, {esr:.5f}, {srf:.3g}),', off


def cap(f, c0, esr, srf, left=1.0, mount=0.0):
    """Ohms (complex) of one capacitor at f: its R-L-C with `left` of its capacitance and `mount` henries more."""
    w = 2 * math.pi * f
    return esr + 1j * (w * (1 / ((2 * math.pi * srf) ** 2 * c0) + mount) - 1 / (w * c0 * left))


def via_pair(depth, apart, radius):
    """Henries of two vias `apart` (centre to centre) running `depth` down side by side: two parallel round wires."""
    return MU0 * depth / math.pi * math.acosh(apart / (2 * radius))


def scan(caps, mount_x):
    """[(Hz, ohms)] of the capacitors (c0, esr, srf, left, mount) in parallel over BAND, 400 points per decade."""
    n = int(400 * math.log10(BAND[1] / BAND[0]))
    fs = [BAND[0] * (BAND[1] / BAND[0]) ** (k / n) for k in range(n + 1)]
    return [(f, abs(1 / sum(1 / cap(f, c0, esr, srf, left, mount * mount_x) for c0, esr, srf, left, mount in caps))) for f in fs]


def peaks(curve):
    return [curve[k] for k in range(1, len(curve) - 1) if curve[k - 1][1] < curve[k][1] > curve[k + 1][1]]


def load(path):
    """[(reference, value, nets, footprint, mm between its first two pads)], and the depth of each copper layer in mm."""
    import pcbnew
    b = pcbnew.LoadBoard(str(path))
    parts = []
    for f in b.GetFootprints():
        pads = list(f.Pads())
        if f.IsDNP() or len(pads) < 2:
            continue
        d = pads[0].GetPosition() - pads[1].GetPosition()
        parts.append((f.GetReference(), f.GetValue(), [p.GetNetname().split("/")[-1] for p in pads], f.GetFPIDAsString(),
                      pcbnew.ToMM(math.hypot(d.x, d.y))))
    planes = {z.GetNetname().split("/")[-1] for z in b.Zones() if z.IsOnLayer(b.GetLayerID(SUPPLY))}
    drills = {pcbnew.ToMM(t.GetDrillValue()) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"}
    text = pathlib.Path(path).read_text()
    if not drills or "(stackup" not in text:
        return parts, planes, None, None            # no copper yet
    stack = re.findall(r'\(layer "([^"]+)"[^()]*(?:\([^()]*\)[^()]*)*?\(thickness ([\d.]+)\)', text[text.index("(stackup"):text.index("(pad_to_mask_clearance")])
    names = [n for n, _ in stack]
    depth = sum(float(t) for _, t in stack[names.index("F.Cu") + 1:names.index(SUPPLY)])
    return parts, planes, max(drills), depth


def strip_h(w, h):
    """Henries per metre of a strip w wide, h over a plane (any unit): Hammerstad's microstrip in air, L = Z0 / c."""
    u = w / h
    z0 = 60 * math.log(8 / u + u / 4) if u < 1 else 120 * math.pi / (u + 1.393 + 0.667 * math.log(u + 1.444))
    return z0 / 299792458


def track_fed(path, net):
    """{P4 pin: [(capacitor, value, part, mm of copper, vias, henries on the nearest plane, henries over ground)]}."""
    import heapq
    import pcbnew
    mm = pcbnew.ToMM
    b = pcbnew.LoadBoard(str(path))
    text = pathlib.Path(path).read_text()
    z, depth = 0.0, {}
    for name, t in re.findall(r'\(layer "([^"]+)"[^()]*(?:\([^()]*\)[^()]*)*?\(thickness ([\d.]+)\)',
                              text[text.index("(stackup"):text.index("(pad_to_mask_clearance")]):
        if name.endswith(".Cu"):
            depth[name] = z
        z += float(t)
    over = {"F.Cu": (depth["In1.Cu"] - depth["F.Cu"],) * 2, "In2.Cu": (depth["In3.Cu"] - depth["In2.Cu"],) * 2,
            "B.Cu": (depth["B.Cu"] - depth["In6.Cu"], depth["B.Cu"] - depth["In6.Cu"])}
    key = lambda q: (round(q[0], 4), round(q[1], 4))
    segs, vias, adj = [], [], {}

    def edge(a, c, *w):
        adj.setdefault(a, []).append((c, w))
        adj.setdefault(c, []).append((a, w))
    for t in b.GetTracks():
        if t.GetNetname() != net:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            vias.append((key((mm(t.GetPosition().x), mm(t.GetPosition().y))), mm(t.GetDrillValue()) / 2))
        elif b.GetLayerName(t.GetLayer()) in over:
            segs.append((b.GetLayerName(t.GetLayer()), (mm(t.GetStart().x), mm(t.GetStart().y)),
                         (mm(t.GetEnd().x), mm(t.GetEnd().y)), mm(t.GetWidth())))

    def proj(seg, q):
        _, a, c, _ = seg
        dx, dy = c[0] - a[0], c[1] - a[1]
        n2 = dx * dx + dy * dy
        u = 0.0 if n2 == 0 else max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / n2))
        return u, (a[0] + u * dx, a[1] + u * dy)
    on = [[(0.0, key(s[1])), (1.0, key(s[2]))] for s in segs]     # every point that lies on a track splits it
    for i, s in enumerate(segs):
        for j, s2 in enumerate(segs):
            if j != i and s2[0] == s[0]:
                on[i] += [(u, key(q)) for q in (s2[1], s2[2]) for u, pt in [proj(s, q)] if math.dist(pt, q) < 1e-3]
        on[i] += [(u, v) for v, _ in vias for u, pt in [proj(s, v)] if math.dist(pt, v) < 0.05]
    pads = {}
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() != net:
                continue
            node = (f.GetReference(), p.GetNumber())
            pads[node] = f
            q = (mm(p.GetPosition().x), mm(p.GetPosition().y))
            for i, s in enumerate(segs):
                u, pt = proj(s, q)
                if p.IsOnLayer(b.GetLayerID(s[0])) and p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(pt[0]), pcbnew.FromMM(pt[1]))):
                    on[i].append((u, key(pt)))
                    edge(node, (s[0],) + key(pt), 0.0, 0.0, 0.0, 0)
            for v, _ in vias:               # a via inside the pad (the ring's capacitors): the pad's copper joins them
                if p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(v[0]), pcbnew.FromMM(v[1]))):
                    for layer in over:
                        if p.IsOnLayer(b.GetLayerID(layer)):
                            edge(node, (layer,) + v, 0.0, 0.0, 0.0, 0)
    for i, (layer, a, c, w) in enumerate(segs):
        pts = sorted(set(on[i]))
        for (u0, p0), (u1, p1) in zip(pts, pts[1:]):
            d = (u1 - u0) * math.dist(a, c)
            edge((layer,) + p0, (layer,) + p1, strip_h(w, over[layer][0]) * d * 1e-3, strip_h(w, over[layer][1]) * d * 1e-3, d, 0)
    for v, r in vias:       # a via joins the three signal layers: one via whichever two of them a path uses
        for la, lb in (("F.Cu", "In2.Cu"), ("In2.Cu", "B.Cu"), ("F.Cu", "B.Cu")):
            lv = via_pair((depth[lb] - depth[la]) * 1e-3, 1e-3, r * 1e-3)
            edge((la,) + v, (lb,) + v, lv, lv, 0.0, 1)

    def least(a, goal, k):
        best, heap = {a: 0.0}, [(0.0, 0.0, 0, 0.0, a)]
        while heap:
            l, other, nv, d, u = heapq.heappop(heap)
            if u == goal:
                return d, nv, l, other
            if l > best[u]:
                continue
            for v, w in adj.get(u, ()):
                nl = l + w[k]
                if nl < best.get(v, math.inf) - 1e-18:   # not for a rounding error: two halves of a via are one via
                    best[v] = nl
                    heapq.heappush(heap, (nl, other + w[1 - k], nv + w[3], d + w[2], v))
        return None
    fitted = {(r["Value"], r["Footprint"]): r["MPN"] for r in csv.DictReader(ct.PARTS.open())}
    out = {}
    for pin in sorted((n for n in pads if n[0] == "U1"), key=lambda n: int(n[1])):
        rows = []
        for c in sorted(n for n in pads if n[0].startswith("C")):
            near, far = least(c, pin, 0), least(c, pin, 1)
            if near is None:            # not joined by copper (yet): an unrouted board; the DRC counts it
                continue
            f = pads[c]
            rows.append((c[0], f.GetValue(), fitted.get((f.GetValue(), f.GetFPIDAsString()), ""), near[0], near[1], near[2], far[2]))
        out[pin[1]] = rows
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", nargs="?", default=str(ROOT / "hardware/core/maratus-core.kicad_pcb"))
    ap.add_argument("--report")
    ap.add_argument("--samsung", nargs="+", metavar="PARTNUMBER")
    args = ap.parse_args()
    if args.samsung:
        for mpn in args.samsung:
            line, off = samsung(mpn)
            print(f"{line}    # the R-L-C is within {100 * off:.0f} % of Samsung's |Z| from 100 kHz to 3 x resonance")
        return
    parts, planes, drill, depth = load(args.board)
    fitted = {(r["Value"], r["Footprint"]): r["MPN"] for r in csv.DictReader(ct.PARTS.open())}
    out, count = [], {}

    def say(s=""):
        print(s)
        out.append(s)

    def rule(status, rid, text):
        count[status] = count.get(status, 0) + 1
        say(f"{status:9s} {rid:3s} {text}")

    def one(a, b="GND"):
        got = [ct.num(v) for r, v, n, _, _ in parts if r[0] == "R" and r[1:].isdigit() and set(n) == {a, b}]
        if len(got) != 1:
            sys.exit(f"check_pdn: expected one resistor between {a} and {b}, found {len(got)}")
        return got[0]

    board = pathlib.Path(args.board).resolve()
    say(f"Rail impedance, {board.relative_to(ROOT) if board.is_relative_to(ROOT) else board}: the capacitors of the plane rails, "
        f"{BAND[0] / 1e3:.0f} kHz to {BAND[1] / 1e6:.0f} MHz, a calculation")
    # the method against what is known: each part alone dips to its resistance at Samsung's resonance, and two unlike
    # parts peak where (1/C1 + 1/C2) / (L1 + L2) puts it
    worst = 0.0
    for c0, esr, srf in MLCC.values():
        f, z = min(scan([(c0, esr, srf, 1.0, 0.0)], 0.0), key=lambda p: p[1])
        worst = max(worst, abs(f / srf - 1), abs(z / esr - 1))
    (c1, _, s1), (c2, _, s2) = MLCC["CL21A226MAQNNNE"], MLCC["CL05B104KO5NNNC"]
    l1, l2 = (1 / ((2 * math.pi * s) ** 2 * c) for c, s in ((c1, s1), (c2, s2)))
    f, _ = max(scan([(c1, 1e-6, s1, 1.0, 0.0), (c2, 1e-6, s2, 1.0, 0.0)], 0.0), key=lambda p: p[1])
    worst = max(worst, abs(f / (math.sqrt((1 / c1 + 1 / c2) / (l1 + l2)) / (2 * math.pi)) - 1))
    say(f"method      every part alone against Samsung's resonance and resistance, a 22 uF with a 100 nF against the formula: "
        f"worst deviation {100 * worst:.1f} %")
    if worst > 0.02:
        sys.exit("check_pdn: the model does not give the known figures")
    bare = drill is None
    if bare:
        say("            this board has no vias or no stack-up yet: the capacitors are listed, no impedance is calculated")
    else:
        say(f"            a capacitor reaches the plane {depth:.2f} mm down ({SUPPLY}) through two vias of {drill:g} mm at its pads")
    say()

    _, b33 = ct.buck(parts, "BUCK3V3_FB")           # the 3.3 V converter on this board, its lowest regulated output
    v33_low = min(b33["vfb"][0], b33["psm"][0]) * (1 + one("3V3", "BUCK3V3_FB") * 0.999 / (one("BUCK3V3_FB") * 1.001))
    if b33['name'] == 'TPS62130':
        v33_low -= 100e-9 * one("3V3", "BUCK3V3_FB") * .999  # worst FB current at the low divider corner
    v33_src = {"TLV62569": "tlv62569 p.4", "TPS62130": "tps62130 p.5"}[b33["name"]]
    hp_amps = sum(next(c[2] for c in check_power.CASES if c[0] == "VDD_HP").values())
    cases = (("3V3", "P1", v33_low - max(ct.V33[0], ct.SUP_VIT), ct.C5_STEP,
              f"the C5 starting to transmit ({ct.C5_STEP * 1e3:.0f} mA, C5 data sheet p.33) from the lowest regulated {v33_low:.3f} V down to "
              f"{max(ct.V33[0], ct.SUP_VIT):g} V ({v33_src}, C5 p.32, TLV803EA29)", True),
             ("PHY_3V3", "PHY", 3.3*.985 - 3.135, .080,
              "U17 DBV minimum DC output, assumed 80 mA PHY and IO step. IP101GRI R01 table 10 requires 3.135 V. "
              "This capacitor-only budget excludes copper and ground drop", True),
             ("VDD_HP", "P2", VDD_HP[1] - VDD_HP[0], hp_amps,
              f"the whole ASSUMED {hp_amps:.2f} A of the core as one step (tools/check_power.py) from the typical {VDD_HP[1]} V down to "
              f"{VDD_HP[0]} V; the converter's own error is not counted", False))
    for net, rid, volts, amps, basis, proven in cases:
        if net not in planes and not bare:
            sys.exit(f"check_pdn: {net} has no zone on {SUPPLY} any more; the via depth of this model is wrong")
        say(f"== {net}")
        caps, kinds = [], {}
        for r, v, n, fp, apart in parts:
            if r[0] != "C" or set(n) != {net, "GND"}:
                continue
            part = fitted.get((v, fp), "")
            if part not in MLCC or (part not in ct.BIAS and MLCC[part][0] >= 0.7e-6):
                sys.exit(f"check_pdn: no Samsung figures for {r} ({v}, {part or 'no part number'}): add it to MLCC, and to BIAS of check_transient.py")
            left = 1 + ct.BIAS[part][ct.BIAS_V.index(ct.RAIL_V[net])] / 100 if part in ct.BIAS else 1.0
            caps.append((*MLCC[part], left, 0.0 if bare else via_pair(depth * 1e-3, apart * 1e-3, drill / 2 * 1e-3)))
            kinds[v, part] = kinds.get((v, part), 0) + 1
        small = sum(c[0] * c[3] for c in caps)
        rule("INFO", rid, f"{len(caps)} capacitors, " + ", ".join(f"{k} x {v}" for (v, _), k in sorted(kinds.items(), key=lambda kv: -kv[1])) +
             f": {small * 1e6:.1f} uF for a small signal at {ct.RAIL_V[net]} V (Samsung's impedance and bias curves; the printed values add up to "
             f"{sum(ct.num(v) * k for (v, _), k in kinds.items()) * 1e6:.1f} uF)" + ("" if bare else f"; via pairs "
             f"{min(c[4] for c in caps) * 1e9:.2f} to {max(c[4] for c in caps) * 1e9:.2f} nH"))
        if bare:
            say()
            continue
        target = volts / amps
        for name, x in (("as calculated", 1.0), (f"via inductance x {MOUNT_X:g}", MOUNT_X)):
            curve = scan(caps, x)
            top_f, top = max(curve, key=lambda p: p[1])
            humps = ", ".join(f"{z * 1e3:.0f} mOhm at {f / 1e6:.3g} MHz" for f, z in peaks(curve)) or "none"
            status = ("PASS" if top < target else "FAIL") if proven else "INFO"
            rule(status, rid, f"{name}: highest {top * 1e3:.0f} mOhm at {top_f / 1e6:.3g} MHz, {top / target * 100:.0f} % of the "
                 f"{target * 1e3:.0f} mOhm that {volts * 1e3:.0f} mV / {amps:.2f} A allow; peaks between capacitors: {humps}")
        say(f"            the limit: {basis}")
        if net == "VDD_HP":
            (f1, z1), (_, z2) = (max(peaks(scan(caps, x)), key=lambda p: p[1], default=(0.0, 0.0)) for x in (1.0, MOUNT_X))
            rule("PASS" if z1 <= target else "FAIL", "P4", f"VDD_HP's highest peak between capacitors {z1 * 1e3:.0f} mOhm at {f1 / 1e6:.3g} MHz "
                 f"({z2 * 1e3:.0f} mOhm with the via inductance x {MOUNT_X:g}) against the {target * 1e3:.0f} mOhm of P2, a project limit "
                 "(Espressif gives none; baseline F5). Model view 1: every capacitor at one point with its via pair, as P2; the four "
                 "pins, each with its own capacitors and via, are not modelled")
        say()
    say("== The P4's rails fed by tracks, from each pin: the capacitor's copper to the pin (mm, vias, nH on the nearest plane / over ground)")
    if bare:
        say("            not calculated: no copper on this board")
    for net, volts in ({} if bare else TRACK_FED).items():
        for pin, rows in track_fed(args.board, net).items():
            for name, k in (("nearest plane", 5), ("over ground", 6)):
                caps = []
                for r, v, part, _, _, *ls in rows:
                    if part not in MLCC or (part not in ct.BIAS and MLCC[part][0] >= 0.7e-6):
                        sys.exit(f"check_pdn: no Samsung figures for {r} ({v}, {part or 'no part number'}): add it to MLCC, and to BIAS of check_transient.py")
                    lo, hi = ct.BIAS[part][:2] if part in ct.BIAS else (0.0, 0.0)
                    caps.append((*MLCC[part], 1 + (lo + (hi - lo) * (volts - ct.BIAS_V[0]) / (ct.BIAS_V[1] - ct.BIAS_V[0])) / 100, ls[k - 5]))
                curve = scan(caps, 1.0)
                at = lambda f: min(curve, key=lambda p: abs(p[0] - f))[1] * 1e3
                top = max(peaks(curve), key=lambda p: p[1], default=None)
                rule("INFO", "P3", f"{net} pin {pin}, {name}: |Z| {at(1e6):.0f} / {at(1e7):.0f} / {at(5e7):.0f} / {at(1e8):.0f} mOhm at "
                     f"1 / 10 / 50 / 100 MHz" + (f", highest peak {top[1] * 1e3:.0f} mOhm at {top[0] / 1e6:.3g} MHz" if top else ""))
            say("            " + ", ".join(f"{r} {v} {d:.1f} mm {n} via{'s' * (n != 1)} {a * 1e9:.1f}/{b * 1e9:.1f} nH" for r, v, _, d, n, a, b in
                                         sorted(rows, key=lambda row: row[5])))
    say()
    say("Summary: " + ", ".join(f"{count.get(k, 0)} {k}" for k in ("PASS", "FAIL", "INFO")) + ". Not covered: under 100 kHz (the converter's "
        "loop), tracks between pad, via and pin on the plane rails, the planes themselves, the C5 module's own capacitors, tolerance, "
        "temperature, the P4's own capacitance on its rails. Measure the rails with a scope on the prototype.")
    if args.report:
        pathlib.Path(args.report).write_text("\n".join(out) + "\n")
    sys.exit(1 if count.get("FAIL") else 0)


if __name__ == "__main__":
    main()
