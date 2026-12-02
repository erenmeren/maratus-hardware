#!/usr/bin/env python3
"""The Core's two TLV62569 converters simulated in ngspice with TI's transient model: start-up, load steps, ripple.

3V3 (U5, 5V_SYS to 3.3 V) and VDD_HP (U4, 3V3 to the P4's core). Coil, feedback divider and feed-forward capacitor
(if fitted) are read from the board file; the output capacitance is what Samsung's bias curves leave of the fitted
capacitors (tools/check_transient.py), on 3V3 plus the C5 module's own. Each rail runs as on the board at its lowest
and highest capacitance and input voltage; 3V3 once more with the feed-forward capacitor the other way.

The model is TI's SLVMBW3A (TLV62569_TRANS, PSpice, WEBENCH 2016), downloaded once from ti.com into out/spice/. One
line is taken out for ngspice: X_U10_U19, an inverter that drives node LDRV a second time, against X_U7_U628. The two
1-ohm gate outputs then hold LDRV at exactly the gates' 0.5 V threshold and the converter stops switching (seen on
2026-12-01); PSpice evidently gets past that point. Without the line the model gives the data sheet's own circuit
(tlv62569.pdf p.8 Figure 5, Table 3) as Figures 14 and 18 show it (case V, the method line); the run stops if a
figure is more than 40 % off. ngspice runs in PSpice compatibility mode (ngbehavior=ps).

Not modelled: the board's copper, the capacitors' ESL and where they sit (one capacitor with 1 mOhm), temperature,
the P4 trimming VDD_HP through FB_DCDC (the divider alone gives 1.2 V), any load but steps of current. Currents
are the budget of tools/check_power.py; base loads and the slew rate are ASSUMED. A simulation of a vendor's
behavioural model, not a measurement: the load step on the prototype settles it.

Run from the repo root, about eight minutes with four jobs. Only the three written signals are kept in memory
(.save): with every node of the model kept, eight jobs at once filled 30 GB on 2026-12-02.
Run from the repo root:
  python3 tools/sim_buck.py [board.kicad_pcb] [--report FILE] [--png DIR] [--jobs N]
python3 (pcbnew, numpy) runs the cases; for --png it starts itself again under out/tools/emenv/bin/python
(matplotlib) to draw out/spice/plot.npz.
"""
import argparse
import concurrent.futures
import pathlib
import subprocess
import sys
import urllib.request
import zipfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPICE = ROOT / "out" / "spice"
PLOTTER = ROOT / "out" / "tools" / "emenv" / "bin" / "python"
URL = "https://www.ti.com/lit/zip/slvmbw3"
DROP = "X_U10_U19         U10_LS_ON_Z LDRV INV_BASIC_GEN PARAMS: VDD=1 VSS=0\n+  VTHRESH=500E-3\n"
ESR = 1e-3              # ASSUMED: the rail's capacitors as one, ohm
SLEW = 1e6              # ASSUMED: A/s of every load step (tlv62569 p.12 Figure 18 uses 1 A/us)
FF = 6.8e-12            # tlv62569 p.9: the feed-forward capacitor for R2 = 100 k
LIGHT = 3e-3            # ASSUMED: A at start-up and at rest (the lighter, the more a PFM converter overshoots)
DT = 10e-9              # s between the written points
# the schedule: enable at 50 us, light load until the base load at T[0], small step T[1]..T[2], peak T[3]..T[4]
T = (1.5e-3, 2.0e-3, 2.3e-3, 2.6e-3, 2.9e-3)
T_END = 3.2e-3
# tlv62569.pdf p.12, read off the graphs (5 V to 1.8 V, Figure 5's parts): Figure 14 at 1 A, Figure 18 0.8 A -> 2 A
SHEET = {"fsw": (1.4e6, "Hz"), "ripple": (8e-3, "V"), "coil": (0.4, "A"), "dip": (0.13, "V"), "over": (0.18, "V")}


def model():
    lib = SPICE / "tlv62569_ngspice.lib"
    if not lib.exists():
        SPICE.mkdir(parents=True, exist_ok=True)
        z = SPICE / "slvmbw3.zip"
        if not z.exists():
            req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
            z.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        with zipfile.ZipFile(z) as f:
            name = next(n for n in f.namelist() if n.endswith("TLV62569_TRANS.lib"))
            text = f.read(name).decode("ascii").replace("\r\n", "\n")
        if text.count(DROP) != 1:
            sys.exit("sim_buck: TI's model has changed: the line taken out for ngspice is not there exactly once")
        lib.write_text(text.replace(DROP, "* X_U10_U19 taken out for ngspice (tools/sim_buck.py)\n"))
    (SPICE / ".spiceinit").write_text("set ngbehavior=ps\n")
    return lib


def pwl(points):
    """Load current: steps at SLEW between the levels of `points` [(time, amperes), ...]."""
    out, last = [(0.0, 0.0)], 0.0
    for t, a in points:
        out += [(t, last), (t + abs(a - last) / SLEW + 1e-9, a)]
        last = a
    return " ".join(f"{t:.10g} {a:.6g}" for t, a in out)


def run(case, lib):
    """Netlist, ngspice, the written waveforms: (case, t, vout, coil current, high-side gate of the model 0/1)."""
    n = case["name"]
    vout = 0.6 * (1 + case["r1"] / case["r2"])
    loads = [(T[0], case["base"]), (T[1], case["base"] + case["small"]), (T[2], case["base"]),
             (T[3], case["peak"]), (T[4], case["base"])]
    cff = f"Cff out fb {case['cff']:.4g}" if case["cff"] else ""
    (SPICE / f"{n}.cir").write_text(f"""* {n}: {case['what']}
.include {lib}
VIN vin 0 {case['vin']}
VEN en 0 PWL(0 0 50u 0 51u {case['vin']})
XU1 en fb sw vin 0 TLV62569_TRANS
L1 sw lx {case['l']:.4g}
RL lx out {case['dcr']:.4g}
C1 out co {case['c']:.4g}
RC co 0 {ESR}
R1 out fb {case['r1']:.6g}
R2 fb 0 {case['r2']:.6g}
{cff}
Rlight out 0 {vout / LIGHT:.6g}
Iload out 0 PWL({pwl(loads)})
.save v(out) i(L1) v(xu1.hdrv)
.tran {DT} {T_END} 0 2n
.control
set wr_singlescale
run
linearize v(out) i(L1) v(xu1.hdrv)
wrdata {n}.dat v(out) i(L1) v(xu1.hdrv)
.endc
.end
""")
    log = (SPICE / f"{n}.log").open("w")
    subprocess.run(["ngspice", "-b", f"{n}.cir"], cwd=SPICE, stdout=log, stderr=subprocess.STDOUT, check=False, timeout=3600)
    dat = SPICE / f"{n}.dat"
    if not dat.exists():
        sys.exit(f"sim_buck: ngspice wrote no data for case {n}, see {SPICE / (n + '.log')}")
    d = np.fromfile(dat, sep=" ").reshape(-1, 4)
    dat.unlink()
    return case, d[:, 0], d[:, 1], d[:, 2], d[:, 3]


def measure(case, t, v, il, gate):
    w = lambda a, b: (t >= a) & (t < b)
    fin = lambda a, b: v[w(b - 50e-6, b)].mean()
    m = {}
    s = w(0, T[0])
    m["start"] = v[s].max()
    base = w(T[1] - 100e-6, T[1])
    m["mean"], m["ripple"], m["coil"] = v[base].mean(), np.ptp(v[base]), np.ptp(il[base])
    up = np.where((gate[base][1:] > 0.5) & (gate[base][:-1] <= 0.5))[0]     # high-side turn-ons (SW rings in power save)
    m["fsw"] = (len(up) - 1) / (t[base][up[-1]] - t[base][up[0]]) if len(up) > 2 else 0.0
    m["light"] = np.ptp(v[w(T[0] - 200e-6, T[0])])
    for key, a, b in (("small", T[1], T[2]), ("peak", T[3], T[4])):
        x = w(a, b)
        i = np.argmin(v[x])
        final = fin(a, b)
        m[key] = v[x][i]                                                    # lowest under the step
        m[key + "_dip"] = m["mean"] - v[x][i]
        m[key + "_ring"] = (v[x][i:].max() - final) / max(final - v[x][i], 1e-9)   # recovery overshoot, share of the dip
        back = w(b, b + 300e-6)
        m[key + "_rel"] = v[back].max()                                     # highest when the step ends
        m[key + "_over"] = v[back].max() - m["mean"]
    return m


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", nargs="?", default=str(ROOT / "hardware/core/maratus-core.kicad_pcb"))
    ap.add_argument("--report")
    ap.add_argument("--png")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--plot", nargs=2, metavar=("NPZ", "DIR"), help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.plot:
        return plot(*map(pathlib.Path, args.plot))
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import check_power
    import check_transient as ct
    parts = ct.load(args.board)
    out, count = [], {}

    def say(s=""):
        print(s)
        out.append(s)

    def rule(status, rid, text):
        count[status] = count.get(status, 0) + 1
        say(f"{status:9s} {rid:3s} {text}")

    def between(kind, a, b="GND"):
        got = [ct.num(v) for r, v, n, _, _ in parts if r[0] == kind and r[1:].isdigit() and n == {a, b}]
        if len(got) > 1:
            sys.exit(f"sim_buck: more than one {kind} between {a} and {b}")
        return got[0] if got else None

    def coil(ref):
        v = next(v for r, v, _, _, _ in parts if r == ref)
        return ct.num(v), ct.COILS[v.split()[1]][0]                        # H, highest DC resistance

    rail = lambda net, bias=True, top=False: ct.rail_c(parts, net, bias, top)
    hp = next(c[2]["U1"] for c in check_power.CASES if c[0] == "VDD_HP")
    v33 = [v * (1 + between("R", "3V3", "BUCK3V3_FB") / between("R", "BUCK3V3_FB")) for v in ct.VFB]
    l5, dcr5 = coil("L101")
    l4, dcr4 = coil("L201")
    ff5 = between("C", "3V3", "BUCK3V3_FB")
    u5 = dict(rail="3V3", l=l5, dcr=dcr5, r1=between("R", "3V3", "BUCK3V3_FB"), r2=between("R", "BUCK3V3_FB"),
              base=0.3, small=ct.C5_STEP, peak=ct.I33_PEAK)
    u4 = dict(rail="VDD_HP", l=l4, dcr=dcr4, r1=between("R", "VDD_HP", "FB_DCDC"), r2=between("R", "FB_DCDC"),
              cff=between("C", "VDD_HP", "FB_DCDC"), base=0.2, small=0.6, peak=hp)
    c33 = (rail("3V3") + ct.C5_OWN / 2, rail("3V3", True, True) + ct.C5_OWN)          # as check_transient T4
    chp = (0.8 * rail("VDD_HP"), rail("VDD_HP"), rail("VDD_HP", True, True))            # 0.8: ASSUMED -20 % tolerance
    weak = 4.13                                                                          # check_transient T11 at 1.85 A
    cases = [
        dict(name="V", what="tlv62569 p.8 Figure 5 and Table 3: 5 V to 1.8 V, 10 uF X7R taken as 8.5 uF at 1.8 V (ASSUMED)",
             rail="sheet", vin=5.0, l=2.2e-6, dcr=0.0352, c=8.5e-6, r1=200e3, r2=100e3, cff=None, base=0.8, small=1.2, peak=0.8),
        dict(u5, name="A1", what="3V3 as on the board, 5.0 V in, least capacitance", vin=5.0, c=c33[0], cff=ff5),
        dict(u5, name="A2", what=f"3V3 with the feed-forward capacitor {'taken off' if ff5 else 'fitted'}, 5.0 V in, least "
             "capacitance", vin=5.0, c=c33[0], cff=None if ff5 else FF),
        dict(u5, name="A3", what=f"3V3 as on the board, {weak} V in (weakest USB-C source), most capacitance", vin=weak, c=c33[1], cff=ff5),
        dict(u5, name="A4", what=f"3V3 as on the board, {ct.USB_V[1]} V in, most capacitance", vin=ct.USB_V[1], c=c33[1], cff=ff5),
        dict(u4, name="B1", what=f"VDD_HP as on the board, {v33[1]:.2f} V in, capacitance under bias", vin=round(v33[1], 3), c=chp[1]),
        dict(u4, name="B2", what=f"VDD_HP as on the board, {v33[0]:.2f} V in, least capacitance", vin=round(v33[0], 3), c=chp[0]),
        dict(u4, name="B3", what=f"VDD_HP as on the board, {v33[2]:.2f} V in, most capacitance", vin=round(v33[2], 3), c=chp[2]),
    ]
    lib = model()
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        res = list(pool.map(lambda c: run(c, lib), cases))
    meas = {c["name"]: measure(*r) for c, r in zip(cases, res)}

    board = pathlib.Path(args.board).resolve()
    say(f"TLV62569 in ngspice, {board.relative_to(ROOT) if board.is_relative_to(ROOT) else board}: TI's transient model "
        "(SLVMBW3A, one line taken out), a simulation")
    v = meas["V"]
    got = {"fsw": v["fsw"], "ripple": v["ripple"], "coil": v["coil"], "dip": v["small_dip"], "over": v["small_over"]}
    worst = max(abs(got[k] / SHEET[k][0] - 1) for k in SHEET)
    say("method      the data sheet's circuit against its Figures 14 and 18 (read off the graphs): " + ", ".join(
        f"{k} {got[k]:.3g} / {SHEET[k][0]:.3g} {SHEET[k][1]}" for k in SHEET) + f"; worst deviation {100 * worst:.0f} %")
    if worst > 0.4:
        sys.exit("sim_buck: the model does not give the data sheet's figures")
    say(f"            load steps at {SLEW / 1e6:g} A/us; {LIGHT * 1e3:g} mA at start-up and at rest; base 0.3 A on 3V3 and "
        "0.2 A on VDD_HP (ASSUMED); capacitors as one with 1 mOhm")
    for c in cases[1:]:
        m, n = meas[c["name"]], c["name"]
        if n in ("A1", "B1"):
            say()
            say(f"== {c['rail']} ({'U5' if c['rail'] == '3V3' else 'U4'}): {c['l'] * 1e6:.1f} uH with {c['dcr'] * 1e3:.0f} mOhm, "
                f"divider {c['r1'] / 1e3:g} k / {c['r2'] / 1e3:g} k")
        ff = f"{c['cff'] * 1e12:g} pF" if c["cff"] else "none"
        say(f"{n}: {c['what']}: {c['c'] * 1e6:.1f} uF, feed-forward {ff}")
        if c["rail"] == "3V3":
            lo, hi = max(ct.V33[0], ct.SUP_VIT), ct.V33[1]
            rule("PASS" if m["start"] < hi else "FAIL", "S1", f"start-up at {LIGHT * 1e3:g} mA: highest {m['start']:.3f} V, limit {hi} V (C5 p.32)")
            rule("PASS" if m["small"] > lo else "FAIL", "S2", f"C5 starts to transmit (+{c['small'] * 1e3:.0f} mA): down {m['small_dip'] * 1e3:.0f} mV "
                 f"to {m['small']:.3f} V, limit {lo} V (C5 p.32, the supervisor tps3839 p.7)")
            rule("PASS" if m["peak"] > lo else "FAIL", "S3", f"{c['base']:g} A to the budget's {c['peak']:g} A: down {m['peak_dip'] * 1e3:.0f} mV to "
                 f"{m['peak']:.3f} V, limit {lo} V")
            rule("PASS" if m["peak_rel"] < hi else "FAIL", "S4", f"the {c['peak']:g} A let go: up {m['peak_over'] * 1e3:.0f} mV to {m['peak_rel']:.3f} V, "
                 f"limit {hi} V")
        else:
            rule("INFO", "S1", f"start-up at {LIGHT * 1e3:g} mA: highest {m['start']:.3f} V")
            rule("INFO", "S2", f"+{c['small']:g} A: down {m['small_dip'] * 1e3:.0f} mV to {m['small']:.3f} V (no limit taken from a data sheet)")
            rule("INFO", "S3", f"{c['base']:g} A to the budget's {c['peak']:g} A: down {m['peak_dip'] * 1e3:.0f} mV to {m['peak']:.3f} V")
            rule("INFO", "S4", f"the {c['peak']:g} A let go: up {m['peak_over'] * 1e3:.0f} mV to {m['peak_rel']:.3f} V")
        rule("INFO", "S5", f"after the {c['peak']:g} A step the output comes back {100 * m['peak_ring']:.0f} % of the dip above its final value "
             "(0 % is no overshoot; the more, the less phase margin; no limit)")
        rule("INFO", "S6", f"{m['mean']:.3f} V at {c['base']:g} A, {m['fsw'] / 1e6:.2f} MHz of switching pulses, ripple {m['ripple'] * 1e3:.1f} mV, coil "
             f"{m['coil']:.2f} A peak to peak; ripple at {LIGHT * 1e3:g} mA (power save) {m['light'] * 1e3:.1f} mV")
    say()
    say("Summary: " + ", ".join(f"{count.get(k, 0)} {k}" for k in ("PASS", "FAIL", "INFO")) + ". Not covered: board copper, capacitor "
        "ESL and placement, temperature, the P4's trimming of VDD_HP, real load shapes. Load steps on the prototype settle it.")
    if args.report:
        pathlib.Path(args.report).write_text("\n".join(out) + "\n")
    if args.png:
        npz = SPICE / "plot.npz"
        keep = {}
        for c, (_, t, v, _, _) in zip(cases, res):
            x = (t < T[0]) | ((t >= T[1] - 10e-6) & (t < T[1] + 60e-6)) | ((t >= T[3] - 10e-6) & (t < T[4] + 60e-6))
            keep[c["name"] + "|" + c["rail"] + "|" + c["what"]] = np.stack((t[x], v[x]))
        np.savez_compressed(npz, **keep)
        subprocess.run([str(PLOTTER), __file__, "--plot", str(npz), args.png], check=True)
    return 1 if count.get("FAIL") else 0


def plot(npz, folder):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    folder.mkdir(parents=True, exist_ok=True)
    data = np.load(npz)
    for rail, title in (("sheet", "the data sheet's circuit (case V)"), ("3V3", "3V3 (U5)"), ("VDD_HP", "VDD_HP (U4)")):
        fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
        for key in data.files:
            name, r, what = key.split("|", 2)
            if r != rail:
                continue
            t, v = data[key]
            spans = ((0, T[0], "start-up", 1e3, "ms"), (T[1] - 10e-6, T[1] + 60e-6, "small step", 1e6, "us"),
                     (T[3] - 10e-6, T[3] + 60e-6, "peak step", 1e6, "us"))
            for k, (a, b, label, scale, unit) in enumerate(spans):
                x = (t >= a) & (t < b)
                ax[k].plot((t[x] - a) * scale, v[x], lw=0.8, label=f"{name}: {what[:70]}")
                ax[k].set_title(f"{title}: {label}")
                ax[k].set_xlabel(unit)
                ax[k].set_ylabel("V")
        ax[0].legend(fontsize=6, loc="lower right")
        fig.tight_layout()
        fig.savefig(folder / f"buck-{rail.lower()}.png", dpi=90)
        plt.close(fig)
    print(f"pictures in {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
