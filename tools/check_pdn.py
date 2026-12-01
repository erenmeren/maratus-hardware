#!/usr/bin/env python3
"""Impedance of the Core's two plane rails (3V3, VDD_HP) as their capacitors make it, 100 kHz to 200 MHz. A calculation.

Every capacitor from the rail to ground is a series R-L-C taken from Samsung's impedance curve (table MLCC), with what
Samsung's bias curve leaves of its capacitance at the rail's voltage (table BIAS of tools/check_transient.py), plus the
inductance of one via pair from its pads down to the rail's plane. All of them stand in parallel at one point. The
highest impedance in the band, times a load step, is how far the step can move the rail (the target impedance method).

On the pessimistic side: the resistance is the lowest of Samsung's curve (at resonance), so peaks come out higher, and
the inductance is the one at resonance (Samsung's own curve has down to 60 % of it at ten times that frequency).
What it does not know: under 100 kHz the converter's loop decides, not the capacitors (tools/check_transient.py T3);
the track from a capacitor's pad to its via and from the plane to the pin; the planes' own capacitance and spreading
inductance; the C5 module's own capacitors; tolerance, temperature, age; the rails fed by tracks (VDD_FLASH, VDD_PSRAM,
VDD_MIPI, 5V_SYS), whose capacitor distances tools/check_layout.py measures. PASS and FAIL compare with data-sheet
figures; INFO has no limit from a data sheet.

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
# Small-signal figures at 0 V and 25 C from Samsung's |Z| and R curves, read 2026-12-01 with --samsung from
# https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=<the part number without its last letter>:
# farads below resonance (median of 1/30 to 1/5 of it), ohms at resonance, resonance in Hz.
MLCC = {"CL05B103KB5NNNC": (9.056e-9, 0.08139, 9.62e7), "CL05B104KO5NNNC": (8.05e-8, 0.02331, 3.27e7),
        "CL05A105KA5NQNC": (7.761e-7, 0.01025, 9.30e6), "CL10A105KB8NNNC": (7.67e-7, 0.01090, 8.25e6),
        "CL10A475KO8NNNC": (3.1e-6, 0.00642, 3.79e6), "CL10A106KP8NNNC": (6.874e-6, 0.00454, 2.35e6),
        "CL21A106KAYNNNE": (7.774e-6, 0.00419, 2.08e6), "CL21A226MAQNNNE": (1.566e-5, 0.00357, 1.37e6)}
VDD_HP = (0.99, 1.1)                    # V, lowest and typical: design-spec section 3 (P4 data sheet)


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
    planes = {z.GetNetname().split("/")[-1] for z in b.Zones() if z.IsOnLayer(pcbnew.In2_Cu)}
    drills = {pcbnew.ToMM(t.GetDrillValue()) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"}
    text = pathlib.Path(path).read_text()
    stack = re.findall(r'\(layer "([^"]+)"[^()]*(?:\([^()]*\)[^()]*)*?\(thickness ([\d.]+)\)', text[text.index("(stackup"):text.index("(pad_to_mask_clearance")])
    names = [n for n, _ in stack]
    depth = sum(float(t) for _, t in stack[names.index("F.Cu") + 1:names.index("In2.Cu")])
    return parts, planes, max(drills), depth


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
    say(f"            a capacitor reaches the plane {depth:.2f} mm down (In2.Cu) through two vias of {drill:g} mm at its pads")
    say()

    v33_low = ct.VFB[0] * (1 + one("3V3", "BUCK3V3_FB") * 0.99 / (one("BUCK3V3_FB") * 1.01))
    hp_amps = sum(next(c[2] for c in check_power.CASES if c[0] == "VDD_HP").values())
    cases = (("3V3", "P1", v33_low - max(ct.V33[0], ct.SUP_VIT), ct.C5_STEP,
              f"the C5 starting to transmit ({ct.C5_STEP * 1e3:.0f} mA, C5 data sheet p.33) from the lowest regulated {v33_low:.3f} V down to "
              f"{max(ct.V33[0], ct.SUP_VIT):g} V (tlv62569 p.4, C5 p.32, tps3839 p.7)", True),
             ("VDD_HP", "P2", VDD_HP[1] - VDD_HP[0], hp_amps,
              f"the whole ASSUMED {hp_amps:.2f} A of the core as one step (tools/check_power.py) from the typical {VDD_HP[1]} V down to "
              f"{VDD_HP[0]} V; the converter's own error is not counted", False))
    for net, rid, volts, amps, basis, proven in cases:
        if net not in planes:
            sys.exit(f"check_pdn: {net} has no zone on In2.Cu any more; the via depth of this model is wrong")
        say(f"== {net}")
        caps, kinds = [], {}
        for r, v, n, fp, apart in parts:
            if r[0] != "C" or set(n) != {net, "GND"}:
                continue
            part = fitted.get((v, fp), "")
            if part not in MLCC or (part not in ct.BIAS and MLCC[part][0] >= 0.7e-6):
                sys.exit(f"check_pdn: no Samsung figures for {r} ({v}, {part or 'no part number'}): add it to MLCC, and to BIAS of check_transient.py")
            left = 1 + ct.BIAS[part][ct.BIAS_V.index(ct.RAIL_V[net])] / 100 if part in ct.BIAS else 1.0
            caps.append((*MLCC[part], left, via_pair(depth * 1e-3, apart * 1e-3, drill / 2 * 1e-3)))
            kinds[v, part] = kinds.get((v, part), 0) + 1
        small = sum(c[0] * c[3] for c in caps)
        rule("INFO", rid, f"{len(caps)} capacitors, " + ", ".join(f"{k} x {v}" for (v, _), k in sorted(kinds.items(), key=lambda kv: -kv[1])) +
             f": {small * 1e6:.1f} uF for a small signal at {ct.RAIL_V[net]} V (Samsung's impedance and bias curves; the printed values add up to "
             f"{sum(ct.num(v) * k for (v, _), k in kinds.items()) * 1e6:.1f} uF); via pairs {min(c[4] for c in caps) * 1e9:.2f} to "
             f"{max(c[4] for c in caps) * 1e9:.2f} nH")
        target = volts / amps
        for name, x in (("as calculated", 1.0), (f"via inductance x {MOUNT_X:g}", MOUNT_X)):
            curve = scan(caps, x)
            top_f, top = max(curve, key=lambda p: p[1])
            humps = ", ".join(f"{z * 1e3:.0f} mOhm at {f / 1e6:.3g} MHz" for f, z in peaks(curve)) or "none"
            status = ("PASS" if top < target else "FAIL") if proven else "INFO"
            rule(status, rid, f"{name}: highest {top * 1e3:.0f} mOhm at {top_f / 1e6:.3g} MHz, {top / target * 100:.0f} % of the "
                 f"{target * 1e3:.0f} mOhm that {volts * 1e3:.0f} mV / {amps:.2f} A allow; peaks between capacitors: {humps}")
        say(f"            the limit: {basis}")
        say()
    say("Summary: " + ", ".join(f"{count.get(k, 0)} {k}" for k in ("PASS", "FAIL", "INFO")) + ". Not covered: under 100 kHz (the converter's "
        "loop), tracks between pad, via and pin, the planes themselves, the C5 module's own capacitors, tolerance, temperature, the rails "
        "fed by tracks. Measure the rails with a scope on the prototype.")
    if args.report:
        pathlib.Path(args.report).write_text("\n".join(out) + "\n")
    sys.exit(1 if count.get("FAIL") else 0)


if __name__ == "__main__":
    main()
