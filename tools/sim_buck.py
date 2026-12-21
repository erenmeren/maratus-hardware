#!/usr/bin/env python3
"""The Core's two converters simulated in ngspice with TI's transient models: start-up, load steps, ripple.

3V3 (U13, a TPS62130, 5V_SYS to 3.3 V) and VDD_HP (U4, a TLV62569, 3V3 to
the P4's core), each with the model of the part the board has. Coil, feedback divider and feed-forward capacitor
(if fitted) are read from the board file; the output capacitance is what Samsung's bias curves leave of the fitted
capacitors (tools/check_transient.py), on 3V3 plus the C5 module's own. Each rail runs as on the board at its lowest
and highest capacitance and input voltage; 3V3 once more with the feed-forward capacitor the other way.

The model is TI's SLVMBW3A (TLV62569_TRANS, PSpice, WEBENCH 2016), downloaded once from ti.com into out/spice/. One
line is taken out for ngspice: X_U10_U19, an inverter that drives node LDRV a second time, against X_U7_U628. The two
1-ohm gate outputs then hold LDRV at exactly the gates' 0.5 V threshold and the converter stops switching (seen on
2026-12-01); PSpice evidently gets past that point. Without the line the model gives the data sheet's own circuit
(tlv62569.pdf p.8 Figure 5, Table 3) as Figures 14 and 18 show it (case V, the method line); the run stops if a
figure is more than 40 % off. ngspice runs in PSpice compatibility mode (ngbehavior=ps).

The TPS62130 is TI's SLVM436C (TPS62130_TRANS, unencrypted PSpice), downloaded once into out/spice/ as well; it runs
unchanged. Its soft-start capacitor is read from the board, and its cases start later to let the soft start finish.
Its check is the data sheet's circuit (tps62130.pdf p.13 Table 9-1, 12 V to 3.3 V) against p.21 Figure 9-20 (the
frequency; the run stops if it is more than 40 % off) and p.23 Figures 9-32 and 9-33 (the step). The model's step is
about half the measured one: the dips and rises of the 3V3 cases are judged times the factor
by which the model falls short of Figures 9-32 and 9-33 (an ASSUMED correction; the raw figure is printed too).

Not modelled: the board's copper, the capacitors' ESL and where they sit (one capacitor with 1 mOhm), temperature,
the P4 trimming VDD_HP through FB_DCDC (the divider alone gives 1.2 V), any load but steps of current. Currents
are the budget of tools/check_power.py; base loads and the slew rate are ASSUMED. A simulation of a vendor's
behavioural model, not a measurement: the load step on the prototype settles it.

Run from the repo root, about eight minutes with four jobs (about half an hour with the TPS62130, whose model is slow). Only the three written signals are kept in memory
(.save): with every node of the model kept, eight jobs at once filled 30 GB on 2026-12-02.
Run from the repo root:
  python3 tools/sim_buck.py [board.kicad_pcb] [--report FILE] [--png DIR] [--jobs N]
python3 (pcbnew, numpy) runs the cases; for --png it starts itself again under out/tools/emenv/bin/python
(matplotlib) to draw out/spice/plot.npz.
"""
import argparse
import os
import concurrent.futures
import pathlib
import subprocess
import sys
import urllib.request
import zipfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPICE = ROOT / "out" / "spice"
PLOT_ENV = ROOT / "out" / "tools" / "emenv" / "bin" / "python"
PLOTTER = os.getenv("PLOT_PYTHON") or (PLOT_ENV if PLOT_ENV.is_file() else sys.executable)
URL = "https://www.ti.com/lit/zip/slvmbw3"
URL_TPS = "https://www.ti.com/lit/zip/slvm436"           # SLVM436C, TPS62130 PSpice transient model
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
# tps62130.pdf, read off the graphs at 300 dpi (ESTIMATE): p.21 Figure 9-20 at 12 V and 0.5 A (2.53 MHz; p.11 says 2.5 MHz
# typical), p.23 Figure 9-32 (0.5 -> 3 A: 0.17 V under) and Figure 9-33 (3 -> 0.5 A: 0.24 V over), edges about 0.5 us
SHEET_TPS = {"fsw": (2.5e6, "Hz"), "dip": (0.17, "V"), "over": (0.24, "V")}
TPS_ISS = 2.3e-6        # tps62130 p.5: SS/TR current, least (2.3 / 2.5 / 2.7 uA); p.16 eq. 10: the ramp ends at 1.25 V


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


def model_tps():
    lib = SPICE / "tps62130_trans.lib"
    if not lib.exists():
        SPICE.mkdir(parents=True, exist_ok=True)
        z = SPICE / "slvm436.zip"
        if not z.exists():
            req = urllib.request.Request(URL_TPS, headers={"User-Agent": "Mozilla/5.0"})
            z.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        with zipfile.ZipFile(z) as f:
            lib.write_bytes(f.read(next(n for n in f.namelist() if n.endswith("tps62130_trans.lib"))))
    (SPICE / ".spiceinit").write_text("set ngbehavior=ps\n")
    return lib


def pwl(points, slew=SLEW):
    """Load current: steps at slew between the levels of `points` [(time, amperes), ...]."""
    out, last = [(0.0, 0.0)], 0.0
    for t, a in points:
        out += [(t, last), (t + abs(a - last) / slew + 1e-9, a)]
        last = a
    return " ".join(f"{t:.10g} {a:.6g}" for t, a in out)


def run(case, lib):
    """Netlist, ngspice, the written waveforms: (case, t, vout, coil current, high-side gate of the model 0/1)."""
    n, tps, t = case["name"], "css" in case, sched(case)
    vout = (0.8 if tps else 0.6) * (1 + case["r1"] / case["r2"])
    loads = [(t[0], case["base"]), (t[1], case["base"] + case["small"]), (t[2], case["base"]),
             (t[3], case["peak"]), (t[4], case["base"])]
    cff = f"Cff out fb {case['cff']:.4g}" if case["cff"] else ""
    # TPS62130: PVIN, AVIN and EN on the input, SS/TR to its capacitor, DEF, FSW, PG and the grounds to ground (the board's
    # U13); the switch node, divided by the input, stands for the model's gate
    ic = (f"XU1 vin vin vin en ss 0 0 0 0 0 0 0 fb out sw sw sw TPS62130_TRANS\nCSS ss 0 {case['css']:.4g}" if tps
          else "XU1 en fb sw vin 0 TLV62569_TRANS")
    gate = "v(sw)" if tps else "v(xu1.hdrv)"
    (SPICE / f"{n}.cir").write_text(f"""* {n}: {case['what']}
.include {lib}
VIN vin 0 {case['vin']}
VEN en 0 PWL(0 0 50u 0 51u {case['vin']})
{ic}
L1 sw lx {case['l']:.4g}
RL lx out {case['dcr']:.4g}
C1 out co {case['c']:.4g}
RC co 0 {ESR}
R1 out fb {case['r1']:.6g}
R2 fb 0 {case['r2']:.6g}
{cff}
Rlight out 0 {vout / LIGHT:.6g}
Iload out 0 PWL({pwl(loads, case.get("slew", SLEW))})
.save v(out) i(L1) {gate}
.tran {DT} {T_END + case.get("shift", 0.0):.6g} 0 {"5n" if tps else "2n"}
.control
set wr_singlescale
run
linearize v(out) i(L1) {gate}
wrdata {n}.dat v(out) i(L1) {gate}
.endc
.end
""")
    dat = SPICE / f"{n}.dat"
    dat.unlink(missing_ok=True)
    with (SPICE / f"{n}.log").open("w") as log:
        subprocess.run(["ngspice", "-b", f"{n}.cir"], cwd=SPICE, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=7200)
    if not dat.exists():
        sys.exit(f"sim_buck: ngspice wrote no data for case {n}, see {SPICE / (n + '.log')}")
    d = np.fromfile(dat, sep=" ").reshape(-1, 4)
    if not np.isfinite(d).all() or d[-1, 0] < T_END + case.get("shift", 0.) - 1.5 * DT:
        sys.exit(f"sim_buck: incomplete trace for {n}")
    dat.unlink()
    return case, d[:, 0], d[:, 1], d[:, 2], d[:, 3] / (case["vin"] if tps else 1.0)


def sched(case):
    """The case's schedule: T, later by the case's shift (a TPS62130's soft start)."""
    return [x + case.get("shift", 0.0) for x in T]


def measure(case, t, v, il, gate):
    T = sched(case)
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
    ref33, b33 = ct.buck(parts, "BUCK3V3_FB")           # the 3.3 V converter U13
    tps = b33["name"] == "TPS62130"
    v33 = [v * (1 + between("R", "3V3", "BUCK3V3_FB") / between("R", "BUCK3V3_FB")) for v in b33["vfb"]]
    l5, dcr5 = coil("L101")
    l4, dcr4 = coil("L201")
    ff5 = between("C", "3V3", "BUCK3V3_FB")
    u5 = dict(rail="3V3", l=l5, dcr=dcr5, r1=between("R", "3V3", "BUCK3V3_FB"), r2=between("R", "BUCK3V3_FB"),
              base=0.3, small=ct.C5_STEP, peak=ct.I33_PEAK)
    if tps:     # its soft start (p.16 eq. 10 with the least current) has to end before the schedule's first load
        css = between("C", "BUCK3V3_SS")
        u5.update(css=css, shift=max(0.0, 50e-6 + css * 1.25 / TPS_ISS + 200e-6 - T[0]))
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
        dict(u5, name="A3", what=f"3V3 as on the board, {weak} V in (low rail scenario), most capacitance", vin=weak, c=c33[1], cff=ff5),
        dict(u5, name="A4", what=f"3V3 as on the board, {ct.USB_V[1]} V in, most capacitance", vin=ct.USB_V[1], c=c33[1], cff=ff5),
        dict(u4, name="B1", what=f"VDD_HP as on the board, {v33[1]:.2f} V in, capacitance under bias", vin=round(v33[1], 3), c=chp[1]),
        dict(u4, name="B2", what=f"VDD_HP as on the board, {v33[0]:.2f} V in, least capacitance", vin=round(v33[0], 3), c=chp[0]),
        dict(u4, name="B3", what=f"VDD_HP as on the board, {v33[2]:.2f} V in, most capacitance", vin=round(v33[2], 3), c=chp[2]),
    ]
    if tps:     # no feed-forward capacitor on a TPS62130 (p.13 Figure 9-1); its own check, the data sheet's circuit
        cases = [c for c in cases if c["name"] != "A2"] + [
            dict(u5, name="W", rail="sheet-tps", what="tps62130 p.13 Figure 9-1 and Table 9-1: 12 V to 3.3 V (the board's divider), "
                 "2.2 uH (DCR as the XAL4020-222, ASSUMED), 22 uF 6.3 V 0805 taken as Samsung's CL21A226MQQNNNE at 3.3 V, 11.2 uF "
                 "(ASSUMED), 3.3 nF soft start, 0.5 -> 3 -> 0.5 A in 0.5 us", vin=12.0, dcr=0.0352, c=22e-6 * (1 - 0.489), cff=None,
                 css=3.3e-9, shift=max(0.0, 50e-6 + 3.3e-9 * 1.25 / TPS_ISS + 200e-6 - T[0]), base=0.5, small=2.5, peak=0.5, slew=5e6)]
    libs = {False: model(), True: model_tps() if tps else None}
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        res = list(pool.map(lambda c: run(c, libs["css" in c]), cases))
    meas = {c["name"]: measure(*r) for c, r in zip(cases, res)}

    board = pathlib.Path(args.board).resolve()
    say(f"{'TLV62569 and TPS62130' if tps else 'TLV62569'} in ngspice, {board.relative_to(ROOT) if board.is_relative_to(ROOT) else board}: "
        "TI's transient model" + ("s (SLVMBW3A, one line taken out; SLVM436C as it is)" if tps else " (SLVMBW3A, one line taken out)")
        + ", a simulation")
    v = meas["V"]
    got = {"fsw": v["fsw"], "ripple": v["ripple"], "coil": v["coil"], "dip": v["small_dip"], "over": v["small_over"]}
    worst = max(abs(got[k] / SHEET[k][0] - 1) for k in SHEET)
    say("method      the data sheet's circuit against its Figures 14 and 18 (read off the graphs): " + ", ".join(
        f"{k} {got[k]:.3g} / {SHEET[k][0]:.3g} {SHEET[k][1]}" for k in SHEET) + f"; worst deviation {100 * worst:.0f} %")
    if worst > 0.4:
        sys.exit("sim_buck: the model does not give the data sheet's figures")
    k_dip = k_over = 1.0
    if tps:
        v = meas["W"]
        got = {"fsw": v["fsw"], "dip": v["small_dip"], "over": v["small_over"]}
        off = {k: got[k] / SHEET_TPS[k][0] - 1 for k in SHEET_TPS}
        k_dip, k_over = (max(1.0, SHEET_TPS[k][0] / got[k]) for k in ("dip", "over"))
        say("method      TPS62130: the data sheet's circuit against its Figures 9-20, 9-32 and 9-33 (read off the graphs): " + ", ".join(
            f"{k} {got[k]:.3g} / {SHEET_TPS[k][0]:.3g} {SHEET_TPS[k][1]} ({100 * off[k]:+.0f} %)" for k in SHEET_TPS)
            + f"; the 3V3 dips below count x {k_dip:.2f} and the rises x {k_over:.2f}, by which the model falls short (ASSUMED)")
        if abs(off["fsw"]) > 0.4:
            sys.exit("sim_buck: the TPS62130 model does not give the data sheet's switching frequency")
    say(f"            load steps at {SLEW / 1e6:g} A/us; {LIGHT * 1e3:g} mA at start-up and at rest; base 0.3 A on 3V3 and "
        "0.2 A on VDD_HP (ASSUMED); capacitors as one with 1 mOhm")
    for c in cases[1:]:
        m, n = meas[c["name"]], c["name"]
        if n == "W":
            continue
        if n in ("A1", "B1"):
            say()
            say(f"== {c['rail']} ({ref33 if c['rail'] == '3V3' else 'U4'}): {c['l'] * 1e6:.1f} uH with {c['dcr'] * 1e3:.0f} mOhm, "
                f"divider {c['r1'] / 1e3:g} k / {c['r2'] / 1e3:g} k" + (f", soft start {c['css'] * 1e9:g} nF" if "css" in c else ""))
        ff = f"{c['cff'] * 1e12:g} pF" if c["cff"] else "none"
        say(f"{n}: {c['what']}: {c['c'] * 1e6:.1f} uF, feed-forward {ff}")
        if c["rail"] == "3V3":
            lo, hi = max(ct.V33[0], ct.SUP_VIT), ct.V33[1]
            # the model's step times the shortfall of the method line (1 for the TLV62569)
            dip = {k: m[k + "_dip"] * k_dip for k in ("small", "peak")}
            low = {k: m["mean"] - dip[k] if k_dip > 1 else m[k] for k in ("small", "peak")}
            rel = m["mean"] + m["peak_over"] * k_over if k_over > 1 else m["peak_rel"]
            raw = lambda x, k: f" (model {x * 1e3:.0f} mV x {k:.2f})" if k > 1 else ""
            rule("PASS" if m["start"] < hi else "FAIL", "S1", f"start-up at {LIGHT * 1e3:g} mA: highest {m['start']:.3f} V, limit {hi} V (C5 p.32)")
            rule("PASS" if low["small"] > lo else "FAIL", "S2", f"C5 starts to transmit (+{c['small'] * 1e3:.0f} mA): down {dip['small'] * 1e3:.0f} mV "
                 f"to {low['small']:.3f} V{raw(m['small_dip'], k_dip)}, limit {lo} V (C5 p.32, TLV803EA29 falling threshold)")
            rule("PASS" if low["peak"] > lo else "FAIL", "S3", f"{c['base']:g} A to the budget's {c['peak']:g} A: down {dip['peak'] * 1e3:.0f} mV to "
                 f"{low['peak']:.3f} V{raw(m['peak_dip'], k_dip)}, limit {lo} V")
            rule("PASS" if rel < hi else "FAIL", "S4", f"the {c['peak']:g} A let go: up {m['peak_over'] * k_over * 1e3:.0f} mV to {rel:.3f} V"
                 f"{raw(m['peak_over'], k_over)}, limit {hi} V")
            worst_lo, worst_hi = min(low.values()), max(rel, m["start"])
            rule("INFO" if worst_lo >= 3.135 and worst_hi <= 3.465 else "REVIEW", "PHY",
                 f"3V3 source envelope {worst_lo:.3f} to {worst_hi:.3f} V vs 3.135 to 3.465 V at IP101GRI "
                 "(R01 table 10; no DC or distribution tolerances included)")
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
    say("Summary: " + ", ".join(f"{count.get(k, 0)} {k}" for k in ("PASS", "FAIL", "REVIEW", "INFO")) + ". Not covered: board copper, capacitor "
        "ESL and placement, temperature, the P4's trimming of VDD_HP, real load shapes. Load steps on the prototype settle it.")
    if args.report:
        pathlib.Path(args.report).write_text("\n".join(out) + "\n")
    if args.png:
        npz = SPICE / "plot.npz"
        keep = {}
        for c, (_, t, v, _, _) in zip(cases, res):
            tc = sched(c)
            x = (t < tc[0]) | ((t >= tc[1] - 10e-6) & (t < tc[1] + 60e-6)) | ((t >= tc[3] - 10e-6) & (t < tc[4] + 60e-6))
            keep[f"{c['name']}|{c['rail']}|{c.get('shift', 0.0)}|{c['what']}"] = np.stack((t[x], v[x]))
        np.savez_compressed(npz, **keep)
        subprocess.run([str(PLOTTER), __file__, "--plot", str(npz), args.png], check=True)
    return 1 if count.get("FAIL") else 0


def plot(npz, folder):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    folder.mkdir(parents=True, exist_ok=True)
    data = np.load(npz)
    for rail, title in (("sheet", "the data sheet's circuit (case V)"), ("sheet-tps", "the TPS62130 data sheet's circuit (case W)"),
                        ("3V3", "3V3"), ("VDD_HP", "VDD_HP (U4)")):
        if not any(k.split("|")[1] == rail for k in data.files):
            continue
        fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
        for key in data.files:
            name, r, s, what = key.split("|", 3)
            if r != rail:
                continue
            t, v = data[key]
            s = float(s)
            spans = ((0, T[0] + s, "start-up", 1e3, "ms"), (T[1] + s - 10e-6, T[1] + s + 60e-6, "small step", 1e6, "us"),
                     (T[3] + s - 10e-6, T[3] + s + 60e-6, "peak step", 1e6, "us"))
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
