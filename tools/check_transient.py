#!/usr/bin/env python3
"""What the Core's supply path does when a source is plugged, taken away or a load steps. A calculation.

Data-sheet figures and formulas applied to the part values read from the board file: the hot-plug clamp, the
start-up sequence, the 3.3 V window with a load step, the output capacitance of the two converters, the mux's
current limit against the budget, the dip when the mux changes source, the accessory switch, loss of power.
Each converter counts with its own data sheet's figures (BUCKS), chosen by its value on the board: U4 is a
TLV62569, the 3.3 V converter U13 a TPS62130.
Currents are the budget of docs/design-spec.md section 3 (as in tools/check_power.py), not measured.

Capacitors count with what Samsung's bias curves leave of them at the rail's voltage; the USB-C source and its
cable are the weakest the USB Type-C specification allows; a plugged-in cable is a resistor and a coil.

What it does not know: the converters' loop (TI gives no model that runs here), contact bounce, the capacitors
over temperature and age, anything the data sheets give only as a typical figure. PASS and FAIL compare with a
figure from a data sheet; WARN is outside what a data sheet proves; INFO has no limit.
Page numbers are PDF pages of docs/reference/.

Run from the repo root:  python3 tools/check_transient.py [board.kicad_pcb] [--report FILE]
"""
import argparse
import csv
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_power  # noqa: E402  (the current budget)

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARTS = ROOT / "hardware" / "inputs" / "jlcpcb-parts.csv"         # value and footprint -> the part fitted

# tps2121.pdf
MUX_ABS, MUX_PIN_ABS = 24.0, 6.0        # p.6: IN1, IN2, OUT; OV1, OV2, PR1 (CP2 is not listed, taken as PR1)
MUX_SLEW = 88.0                         # p.13 Table 9-1: V/s at 5 V with CSS = 1 uF; 780 at 100 nF, 8.8 at 10 uF
MUX_TOL = 0.5                           # p.8: 2 / 2.5 / 3 A at 44.2 k and 1 / 1.5 / 2 A at 80 k
MUX_TFSW = 5e-6                         # p.7: fast switchover time, typical; no maximum is given
MUX_OFS = 0.040                         # p.8: comparator offset PR1 against CP2, 5 / 20 / 40 mV
ilm = lambda r: 65.2 / (r / 1e3) ** 0.861                               # p.13 eq. 2, A
dip = lambda vsw, i, c, t=MUX_TFSW: vsw - t * i / c                     # p.15 eq. 3-4
# smaj5.0a_vishay.pdf p.2
TVS_CLAMP = 9.2                         # V at 43.5 A
# tlv62569.pdf
VFB = (0.588, 0.600, 0.612)             # p.4
BUCK_UVLO = 2.45 + 0.10                 # p.4: falling 2.3 typ, 2.45 max, hysteresis 100 mV
BUCK_TSS = 800e-6                       # p.4, DBV package
BUCK_RDS = 0.100                        # p.5: high-side FET, typical. The inductor's resistance is not counted
BUCK_FSW, BUCK_ILIM = 1.5e6, 3.0        # p.5: switching frequency, high-side current limit (DBV)
BUCK_SAT = 1.3                          # p.10: the coil's saturation current 20 to 30 % over its highest current
BUCK_L_LOW = 0.7                        # p.9 note 1: the effective inductance can be 30 % lower
BUCK_C_SPREAD = (0.5, 1.2)              # p.9 note 2: a capacitance in Table 4 stands for -50 to +20 % of it
proven = lambda vout: (44e-6 if vout < 1.2 else 22e-6 if vout < 1.8 else 10e-6, 44e-6)   # p.9 Table 4, the 2.2 uH rows
BUCK_STEP = 0.2 / 1.2                   # p.12 Figure 18, read off the graph: 0.2 V under for 0.8 A -> 2 A. V per A
BUCK_PSM = 0.02                         # p.11 Figure 10, read off the graph: up to 2 % high at light load
# tps62130.pdf (the 3.3 V converter U13, EN on 5V_SYS)
TPS_VFB = (0.7856, 0.800, 0.8144)       # p.5: PWM, VIN >= VOUT + 1 V (5V_SYS can be closer to 3V3: no figure for that)
TPS_PSM = (0.7816, 0.8224)              # p.5: power save mode, COUT 22 uF
TPS_UVLO = 2.8 + 0.2                    # p.5: falling 2.6 / 2.7 / 2.8 V, hysteresis 200 mV (typical, the only figure)
TPS_ISS, TPS_VSS = 2.7e-6, 1.25         # p.5: SS/TR current 2.3 / 2.5 / 2.7 uA; p.16 eq. 10: t_SS = C_SS x 1.25 V / I_SS
TPS_RDS = 0.170                         # p.5: high-side FET, max at VIN >= 6 V; at 3 V only 120 mOhm typical is given
TPS_FSW = ((4.1, 0.5e6), (5.5, 2.2e6))  # p.21 Figure 9-20 (3.3 V out, FSW low), the 3 A curve's lower edge, read off the
                                        # graph: lowest 5V_SYS (T11) and highest input; the frequency falls with the input
TPS_ILIM = 4.9                          # p.5: high-side current limit 3.6 / 4.2 / 4.9 A (12 V, 25 C)
TPS_SAT = 1.2                           # p.15: about 20 % margin on the coil's highest current
TPS_PROVEN = (10e-6, 200e-6)            # p.14 Table 9-2, the 2.2 uH row; its note 1: -50 / +20 % (p.13: application
                                        # information, not part of TI's specification)
TPS_STEP = 0.17 / 2.5                   # p.23 Figure 9-32, read off the graph: 0.17 V under for 0.5 A -> 3 A with one 22 uF
# One set per converter type, chosen by the part's value on the board. TPS62130 p.15 eq. 8 wants the least effective
# inductance and gives no figure: the TLV62569's 30 % is kept for both. Its Table 9-2 note 1 spreads as Table 4's note 2.
BUCKS = {"TLV62569DBVR": dict(name="TLV62569", vfb=VFB, psm=(VFB[0], VFB[2] * (1 + BUCK_PSM)), uvlo=BUCK_UVLO, rds=BUCK_RDS,
                              fsw=((None, BUCK_FSW),), ilim=BUCK_ILIM, sat=BUCK_SAT, proven=proven, step=BUCK_STEP,
                              window="tlv62569 p.4, p.11", step_src="tlv62569 p.12 Figure 18 scaled by the step, ASSUMED: its circuit, not ours",
                              table="TLV62569's table covers (tlv62569 p.9 Table 4 with its note 2)", coil="tlv62569 p.5, p.10"),
         "TPS62130RGTR": dict(name="TPS62130", vfb=TPS_VFB, psm=TPS_PSM, uvlo=TPS_UVLO, rds=TPS_RDS, fsw=TPS_FSW, ilim=TPS_ILIM,
                              sat=TPS_SAT, proven=lambda vout: TPS_PROVEN, step=TPS_STEP, window="tps62130 p.5",
                              step_src="tps62130 p.23 Figure 9-32 scaled by the step, read off the graph, ASSUMED: its circuit "
                              "with one 22 uF, not ours", table="TPS62130's table covers (tps62130 p.14 Table 9-2 with its note 1)",
                              coil="tps62130 p.5, p.15, p.21 Figure 9-20")}
# tps2553.pdf p.16-17 eq. 1-3 (mA, kOhm); p.6 rise time 0.7 ms at 2.5 V, 1.1 ms at 6.5 V; p.16 deglitch 7.5 ms typ
ios = lambda r: tuple(k / (r / 1e3) ** e / 1e3 for k, e in ((25230, 1.016), (23950, 0.977), (22980, 0.94)))
ACC_TR, ACC_DEGLITCH = 0.7e-3, 7.5e-3
# TLV803EA29 DBZ. Max falling and hysteresis, minimum timeout, 10% overdrive delay max.
SUP_VIT, SUP_HYS, SUP_TD, SUP_TPD = 2.93*1.02, 2.93*1.02*.015, .130, 50e-6
# esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf p.32 Table 6-2 (3.0 to 3.6 V), p.33 Table 6-5 (403 mA peak at 5 GHz);
# esp-hardware-design-guidelines-en-master-esp32p4.pdf p.11 (3.0 to 3.6 V), p.14 Table 2; esp32-p4_datasheet_en.pdf p.90
V33 = (3.0, 3.6)
C5_STEP = 0.403
T_STBL = 50e-6
VIL_NRST = 0.25
I33_PEAK = 1.31                         # 1.228 A stress vector in revd_paths.py + 82 mA
MUX_RON, ACC_RON = 0.085, 0.135         # tps2121.pdf p.7 (to 85 C), tps2553.pdf p.6 (DBV, over temperature): maximum
TVS = (7.25, (TVS_CLAMP - 7.25) / 43.5)  # smaj5.0a p.2: highest breakdown voltage, ohm from there to the clamp point
CONTACT_R = 0.050                       # one contact of the rear socket: 20 mOhm at most (kinghelm_kh-2.54fh-2x12p-h5.0.pdf),
                                        # 50 mOhm kept as margin
# Coils: (highest DC resistance in ohm, saturation current in A). coilcraft_xal4020.pdf p.1, sunlord_wpn_series.pdf p.4
COILS = {"XAL4020-222ME": (0.0387, 5.6), "WPN252010U2R2MT": (0.096, 2.60)}
# The C5 module's own capacitors on its supply, esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf p.47 Figure 8-1:
# C21, C29, C30 10 uF; C19, C20, C26 1 uF; C4, C8, C12, C15 0.1 uF; C14 10 nF. The parts are not named.
C5_OWN = 3 * 10e-6 + 3 * 1e-6 + 4 * 0.1e-6 + 10e-9
# USB Type-C Cable and Connector Specification, Release 2.0 (usb.org; not in docs/reference). p.226: a charger gives
# 4.75 to 5.5 V at no load and 4.0 to 5.5 V at 3 A at its cable's end; p.140: a cable may drop 500 mV on VBUS and
# 250 mV on ground at its rated current.
USB_V, USB_R = (4.75, 5.5), 0.75 / 3.0
CABLE_L, CABLE_M, CABLE_R = 0.7e-6, 2.0, 0.05     # ASSUMED: H per metre (two wires 1.5 mm apart), metres, ohm of a good cable
# Capacitance change under DC bias in % at BIAS_V volts and 25 C: Samsung's characteristic data, read 2026-11-30 from
# https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=<the part number without its last letter>
# (CL05A475MP5NRNC read 2026-12-14; the column at 9 V, for the Dock's input, 2026-12-25). Typical curves; tolerance (K 10 %, M 20 %), temperature and age come on top.
BIAS_V = (1.1, 3.3, 5.0, 9.0)
BIAS = {"CL21A226MAQNNNE": (-2.1, -32.3, -51.3, -74.6), "CL21A106KAYNNNE": (-3.5, -30.5, -50.3, -74.8), "CL10A106MA8NRNC": (-4.7, -34.0, -52.8, -75.8), "CL10A106KP8NNNC": (-13.0, -55.7, -71.7),
        "CL10A475KO8NNNC": (-4.7, -30.4, -49.9), "CL10A105KB8NNNC": (-1.1, -18.4, -34.4), "CL05A105KA5NQNC": (-3.4, -27.1, -44.8),
        "CL05B104KO5NNNC": (0.1, -3.9, -9.5), "CL05A475MP5NRNC": (-17.3, -63.2, -77.5)}
RAIL_V = {"VBUS": 5.0, "VIN": 5.0, "5V_DOCK": 5.0, "5V_LED": 5.0, "VBUS_9V": 9.0, "9V_SW": 9.0, "5V_SYS": 5.0, "V_ACC": 5.0, "PHY_3V3": 3.3, "CC_3V3": 3.3, "3V3": 3.3, "VDD_HP": 1.1}


def plug(volts, r, l, c, tvs=TVS, dt=2e-9):
    """Peak volts on the input capacitor and peak amperes when a live cable (r, l) is plugged into c and the TVS."""
    i = u = top_u = top_i = 0.0
    for _ in range(int(12 * 2 * math.pi * math.sqrt(l * c) / dt)):
        i += dt * (volts - r * i - u) / l
        u += dt * (i - (max(0.0, u - tvs[0]) / tvs[1] if tvs else 0.0)) / c
        top_u, top_i = max(top_u, u), max(top_i, i)
    return top_u, top_i


def num(value):
    m = re.match(r"([\d.]+)\s*([pnuµkM]?)", value)
    return float(m[1]) * {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "k": 1e3, "M": 1e6, "": 1.0}[m[2]]


def load(path):
    import pcbnew
    b = pcbnew.LoadBoard(str(path))
    return [(f.GetReference(), f.GetValue(), frozenset(p.GetNetname().split("/")[-1] for p in f.Pads() if p.GetNumber()), f.GetFPIDAsString(),
             [p.GetNetname().split("/")[-1] for p in f.Pads() if p.GetNumber()]) for f in b.GetFootprints() if not f.IsDNP()]


def rail_c(parts, net, bias=False, top=False):
    """Farads from net to ground: as printed; under the rail's DC voltage; with every part at the top of its tolerance."""
    fitted = {(r["Value"], r["Footprint"]): r["MPN"] for r in csv.DictReader(PARTS.open())}
    total = 0.0
    for r, v, n, fp, _ in parts:
        if r[0] != "C" or n != {net, "GND"}:
            continue
        c, part = num(v), fitted.get((v, fp), "")
        if bias and part not in BIAS and c >= 1e-6:
            sys.exit(f"check_transient: no bias curve for {r} ({v}, {part or 'no part number'})")
        if bias and part in BIAS:
            c *= (1 + BIAS[part][BIAS_V.index(RAIL_V[net])] / 100) * (1 + ({"K": 0.1, "M": 0.2}[part[8]] if top else 0))
        total += c
    return total


def buck(parts, fb):
    """The converter on feedback net fb: its reference and its set of figures from BUCKS."""
    for r, v, n, _, _ in parts:
        if fb in n and v in BUCKS:
            return r, BUCKS[v]
    sys.exit(f"check_transient: no converter of a type in BUCKS on {fb}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", nargs="?", default=str(ROOT / "hardware/core/maratus-core.kicad_pcb"))
    ap.add_argument("--report")
    args = ap.parse_args()
    parts = load(args.board)
    out, count = [], {}

    def say(s=""):
        print(s)
        out.append(s)

    def rule(status, rid, text):
        count[status] = count.get(status, 0) + 1
        say(f"{status:9s} {rid:3s} {text}")

    def one(kind, a, b="GND"):
        got = [num(v) for r, v, n, _, _ in parts if r[0] == kind and r[1:].isdigit() and n == {a, b}]
        if len(got) != 1:
            sys.exit(f"check_transient: expected one {kind} between {a} and {b}, found {len(got)}")
        return got[0]

    rail = lambda net, bias=False, top=False: rail_c(parts, net, bias, top)

    volts = lambda net: min(float(re.search(r"([\d.]+)V", v)[1]) for r, v, n, _, _ in parts if r[0] == "C" and n == {net, "GND"}
                            and re.search(r"[\d.]+V", v))
    coil = lambda ref: next((num(v), *COILS[v.split()[1]]) for r, v, _, _, _ in parts if r == ref)     # H, ohm, A
    div = lambda top, mid: one("R", mid) / (one("R", top, mid) + one("R", mid))

    board = pathlib.Path(args.board).resolve()
    say(f"Supply path under change, {board.relative_to(ROOT) if board.is_relative_to(ROOT) else board}: a calculation from data-sheet figures")
    # the formulas against the data sheets' own numbers
    zeta = CABLE_R / 2 * math.sqrt(0.66e-6 / (CABLE_L * CABLE_M))           # a damped step: 1 + exp(-pi zeta / sqrt(1 - zeta^2))
    worst = max(abs(ilm(44.2e3) / 2.5 - 1), abs(ilm(80e3) / 1.5 - 1), abs(dip(3.5, 1.0, 10e-6) / 3.0 - 1),
                abs(ios(49.9e3)[1] / 0.520 - 1),
                abs(plug(1.0, CABLE_R, CABLE_L * CABLE_M, 0.66e-6, None)[0] / (1 + math.exp(-math.pi * zeta / math.sqrt(1 - zeta ** 2))) - 1))
    say(f"method      mux limit at 44.2 k and 80 k, TI's dip example (3.0 V), TPS2553 limit at 49.9 k, a plugged cable without "
        f"TVS against the formula: worst deviation {100 * worst:.1f} %")
    if worst > 0.02:
        sys.exit("check_transient: the formulas do not give the data sheets' figures")
    say()

    load5 = dict(next(c[2] for c in check_power.CASES if c[0] == "5V_SYS"))     # U13, U9 at its highest limit, amplifier
    alone = sum(a for part, a in load5.items() if part != "U9")
    c5v, c33 = rail("5V_SYS"), rail("3V3")
    c5v_b, c33_b, cacc_b, cin_b = rail("5V_SYS", True), rail("3V3", True), rail("V_ACC", True), min(rail("VBUS", True), rail("VIN", True))
    l5, dcr5, sat5 = coil("L101")
    l4, dcr4, sat4 = coil("L201")
    p1 = next(nets for r, _, _, _, nets in parts if r == "P1")
    contacts = CONTACT_R / p1.count("VIN") + CONTACT_R / p1.count("GND")
    r_ilm = one("R", "MUX_ILM")
    lim = ilm(r_ilm)
    acc = ios(one("R", "ACC_ILIM"))
    slew = MUX_SLEW * 1e-6 / one("C", "MUX_SS")
    pr1, cp2, ov = div("VIN", "MUX_PR1"), div("3V3", "MUX_CP2"), div("VIN", "MUX_OV1")
    r1, r2 = one("R", "3V3", "BUCK3V3_FB"), one("R", "BUCK3V3_FB")
    ref33, b33 = buck(parts, "BUCK3V3_FB")
    refhp, bhp = buck(parts, "FB_DCDC")
    v33 = [v * (1 + r1 * (1 + s) / (r2 * (1 - s))) for v, s in zip(b33["vfb"], (-0.001, 0, 0.001))]
    psm = [v * (1 + r1 * (1 + s) / (r2 * (1 - s))) for v, s in zip(b33["psm"], (-0.001, 0.001))]      # light load
    need = V33[0] + I33_PEAK * (b33["rds"] + dcr5)      # the input that holds 3.0 V in 100 % mode (tps62130 p.12 eq. 3)

    say("== Plugging in (USB-C or the rear contacts)")
    pins = max(TVS_CLAMP * x for x in (pr1, ov))
    ok = TVS_CLAMP < MUX_ABS and pins < MUX_PIN_ABS and TVS_CLAMP < min(volts("VBUS"), volts("VIN"))
    rule("PASS" if ok else "FAIL", "T1", f"input spike held by the TVS at {TVS_CLAMP} V: mux input rated {MUX_ABS:.0f} V, its divider pins see "
         f"{pins:.2f} V (rated {MUX_PIN_ABS:.0f} V), input capacitors {min(volts('VBUS'), volts('VIN')):.0f} V (smaj5.0a p.2, tps2121 p.6)")
    cable = CABLE_L * CABLE_M
    held, amps = plug(USB_V[1], CABLE_R, cable, cin_b)
    free = plug(USB_V[1], CABLE_R, cable, cin_b, None)[0]
    rule("PASS" if held < MUX_ABS else "FAIL", "T1", f"a live {USB_V[1]} V cable of {CABLE_M:g} m ({cable * 1e6:.1f} uH, {CABLE_R * 1e3:.0f} mOhm, ASSUMED) "
         f"plugged into the input: {held:.1f} V with the TVS, {free:.1f} V without it, {amps:.1f} A in the cable for a few microseconds")
    rule("INFO", "T1", f"on each input before the mux: {rail('VBUS') * 1e6:.1f} uF as printed, {cin_b * 1e6:.2f} uF at 5 V (Samsung's bias "
         "curve); the rest is behind the mux's soft start")
    t_buck, t_sup, t_5v = b33["uvlo"] / slew, (2.93*.98*1.009) / slew, 5.0 / slew
    if b33["name"] == "TLV62569":
        i_start = c33 * BUCK_UVLO / BUCK_TSS
        how = f"charges {c33 * 1e6:.1f} uF with about {i_start:.2f} A for {BUCK_TSS * 1e3:.1f} ms"
    else:   # EN on 5V_SYS: it starts at its UVLO, ramps with the soft start, then follows 5V_SYS in 100 % mode (p.12)
        t_ss = one("C", "BUCK3V3_SS") * TPS_VSS / TPS_ISS
        i_start = c33 * v33[1] / t_ss
        how = (f"ramps {c33 * 1e6:.1f} uF towards {v33[1]:.2f} V in {t_ss * 1e3:.2f} ms at the shortest (tps62130 p.5, p.16 eq. 10) "
               f"with about {i_start:.2f} A, then follows 5V_SYS with {c33 * slew * 1e3:.1f} mA")
    rule("PASS" if i_start < lim - MUX_TOL else "FAIL", "T2", f"start-up: 5V_SYS rises at {slew:.0f} V/s and charges {c5v * 1e6:.1f} uF with "
         f"{c5v * slew * 1e3:.1f} mA; {ref33} starts at {b33['uvlo']:.2f} V ({t_buck * 1e3:.0f} ms) and {how} (mux limit at least "
         f"{lim - MUX_TOL:.2f} A)")
    margin = t_sup + SUP_TD - t_5v
    rule("PASS" if margin > T_STBL else "FAIL", "T2", f"reset: 3V3 passes {2.93*.98*1.009:.3f} V earliest at {t_sup * 1e3:.0f} ms, P4_EN is let go "
         f"{SUP_TD * 1e3:.0f} ms later at the earliest, 5V_SYS is at 5 V after {t_5v * 1e3:.0f} ms: rails stable {margin * 1e3:.0f} ms before, "
         f"{T_STBL * 1e6:.0f} us needed (TLV803E switching characteristics, P4 guidelines p.14)")
    say()

    say(f"== 3.3 V ({ref33}) and the core converter ({refhp})")
    tol = 100 * (b33["vfb"][2] / b33["vfb"][1] - 1)
    light = f"up to {psm[1]:.2f} V at light load" if b33["name"] == "TLV62569" else f"{psm[0]:.3f} to {psm[1]:.3f} V in power save mode"
    rule("PASS" if psm[1] < V33[1] else "FAIL", "T3", f"3V3 is {v33[0]:.3f} / {v33[1]:.3f} / {v33[2]:.3f} V (feedback +/-{tol:.2g} %, "
         f"resistors 0.1 %), {light}: below {V33[1]} V ({b33['window']}; C5 p.32)")
    v_lo = min(v33[0], psm[0])
    low = v_lo - b33["step"] * C5_STEP
    rule("PASS" if low > max(V33[0], SUP_VIT) else "FAIL", "T3", f"C5 starts to transmit ({C5_STEP * 1e3:.0f} mA step): 3V3 down to about {low:.3f} V, "
         f"limit {V33[0]} V and the supervisor's {SUP_VIT:.4f} V; a step of {(v_lo - max(V33[0], SUP_VIT)) / b33['step']:.2f} A would reach it "
         f"({b33['step_src']})")
    for net, b, own, note in (("3V3", b33, C5_OWN, f"and the C5 module brings {C5_OWN * 1e6:.1f} uF of its own (parts not named; half "
                               "of it or more is left under bias, C5 data sheet p.47)"), ("VDD_HP", bhp, 0.0, "the values of Espressif's EV board")):
        # 3V3: Espressif's EV board (SCH_ESP32-P4X_FUNCTION_EV_BOARD_V1.7 p.6, U11 and L4) feeds its 3.3 V rail, with the
        # same P4 capacitors and a module, from a TLV62569 and 2.2 uH coil, feed-forward capacitor not fitted
        lo, hi = (k * c for k, c in zip(BUCK_C_SPREAD, b["proven"](RAIL_V[net])))
        low, high = rail(net, True) + own * BUCK_C_SPREAD[0], rail(net, True, True) + own
        inside = lo <= low and high <= hi
        ev = "; Espressif's EV board runs its 3.3 V rail from the same converter and coil (its schematic p.6)" if b["name"] == "TLV62569" else ""
        rule("PASS" if inside else "WARN", "T4", f"{net}: {rail(net) * 1e6:.1f} uF fitted is {rail(net, True) * 1e6:.1f} uF at {RAIL_V[net]} V "
             f"(Samsung's bias curves; {rail(net, True, True) * 1e6:.1f} uF with every part at the top of its tolerance), {note}: "
             f"{low * 1e6:.0f} to {high * 1e6:.0f} uF against the {lo * 1e6:.0f} to {hi * 1e6:.0f} uF that the {b['table']}"
             + ("" if inside else f". Stability is not proven by the data sheet{ev}. Load-step test on the prototype"))
    hp = next(c[2]["U1"] for c in check_power.CASES if c[0] == "VDD_HP")
    for ref, name, vin, vout, amps, l, sat, b in (("L101", ref33, USB_V[1], v33[1], I33_PEAK, l5, sat5, b33),
                                                  ("L201", refhp, v33[2], 1.3, hp, l4, sat4, bhp)):
        # the frequency at each input the converter's data sheet gives (None: the converter's own input above)
        peak, vin, fsw = max((amps + vout * (1 - vout / (v or vin)) / (l * BUCK_L_LOW * f) / 2, v or vin, f) for v, f in b["fsw"])
        rule("PASS" if sat >= b["sat"] * peak else "FAIL", "T10", f"{ref} at {name}: {peak:.2f} A at the ripple's top ({amps:.2f} A out, {vin:.2f} V "
             f"in, {vout:.2f} V out, " + (f"{fsw / 1e6:.1f} MHz, " if len(b["fsw"]) > 1 else "") + f"30 % less inductance), saturation "
             f"{sat:g} A, {b['sat']:g} x needed = {b['sat'] * peak:.2f} A"
             + (f"; under the converter's {b['ilim']:g} A limit, so the coil saturates first in a short" if sat < b["ilim"] else "")
             + f" ({b['coil']}; coil data sheets)")
    say()

    say("== Power mux U6")
    for label, amps, status in ((f"the Core alone draws {alone:.2f} A", alone, None), (f"with a 0.5 A accessory {alone + 0.5:.2f} A", alone + 0.5, None),
                                (f"with the accessory switch at its highest limit {sum(load5.values()):.2f} A", sum(load5.values()), "FAIL")):
        m = lim - MUX_TOL - amps
        rule("PASS" if m >= 0 else status or "WARN", "T5", f"current limit {lim - MUX_TOL:.2f} / {lim:.2f} / {lim + MUX_TOL:.2f} A "
             f"at {r_ilm / 1e3:g} k; {label}: {m:+.2f} A to the lowest limit (tps2121 p.8, p.13)")
    i_max = sum(load5.values())
    # XREF mode with hysteresis (tps2121 p.18 Table 9-3, p.27 Figure 10-12): PR1 = VIN through r_top / r_bot against a
    # fixed CP2 = cp2 x 3V3; r_h from ST to PR1, ST pulled to 3V3 through r_p on IN1 and held low on IN2.
    r_top, r_bot, r_h, r_p = one("R", "VIN", "MUX_PR1"), one("R", "MUX_PR1"), one("R", "PWR_SRC_ST", "MUX_PR1"), one("R", "3V3", "PWR_SRC_ST")
    g = 1 / r_top + 1 / r_bot
    fall = lambda v: r_top * (cp2 * v * (g + 1 / (r_h + r_p)) - v / (r_h + r_p))        # leaves IN1 below this VIN
    rise = lambda v: r_top * cp2 * v * (g + 1 / r_h)                                    # takes IN1 back above it
    spread = 0.02 * ((1 - cp2) + (1 - pr1))          # 1 % resistors, both dividers the wrong way
    ofs = MUX_OFS / pr1
    f_lo, f_hi = fall(v33[0]) * (1 - spread) - ofs, fall(v33[2]) * (1 + spread) + ofs
    r_lo, r_hi = rise(v33[0]) * (1 - spread) - ofs, rise(v33[2]) * (1 + spread) + ofs
    gap = (rise(v33[0]) - fall(v33[0])) * 0.98                                          # the least between the two
    rule("PASS" if cp2 * v33[0] > 1.10 else "FAIL", "T6", f"reference on CP2 {cp2 * v33[1]:.2f} V ({cp2 * v33[0]:.2f} V at least): above "
         "the 1.10 V that turns fast switchover on (tps2121 p.8, p.18)")
    low = [dip(v, i_max, c5v_b) for v in (fall(v33[1]), f_lo)]
    rule("PASS" if low[1] > need else "FAIL", "T6", f"rear power taken away with USB-C plugged in: the mux changes over at VIN = "
         f"{fall(v33[1]):.2f} V ({f_lo:.2f} to {f_hi:.2f} V), 5V_SYS dips to {low[0]:.2f} V ({low[1]:.2f} V worst) at {i_max:.2f} A and "
         f"{c5v_b * 1e6:.1f} uF (what bias leaves of {c5v * 1e6:.1f} uF); {ref33} needs {need:.2f} V to hold {V33[0]} V with its coil's "
         f"{dcr5 * 1e3:.1f} mOhm (tps2121 p.7, p.15)")
    path = USB_R + contacts
    rule("PASS" if gap >= i_max * path else "WARN", "T7", f"both inputs live: the mux leaves the rear input under {fall(v33[1]):.2f} V and takes "
         f"it back over {rise(v33[1]):.2f} V ({r_lo:.2f} to {r_hi:.2f} V), whatever VBUS is; at least {gap:.2f} V between the two, so a rear "
         f"path of up to {gap / i_max * 1e3:.0f} mOhm at {i_max:.2f} A cannot make it hand the load back and forth. A cable at the USB "
         f"Type-C limit and the contacts have {path * 1e3:.0f} mOhm")
    weak = USB_V[0] - i_max * path
    rule("INFO", "T7", f"the weakest rear source the specification allows gives {weak:.2f} V at {i_max:.2f} A: "
         + ("it keeps the load over all tolerances" if weak > f_hi else f"it keeps the load at nominal values; with every tolerance "
            f"against it (leaving point {f_hi:.2f} V) the mux goes to USB-C and stays there")
         + f". A rear source under {r_hi:.2f} V with no load may stay second to USB-C until USB-C is unplugged")
    st = 1 - r_p * (1 - cp2) / (r_h + r_p)          # ST as a share of 3V3 on IN1, PR1 at the change-over point
    rule("PASS" if st > 0.75 else "FAIL", "T7", f"PWR_SRC_ST reads {st:.2f} x 3V3 as high with the hysteresis resistor's "
         f"{r_h / 1e3:g} k on it: the P4 needs 0.75 x (P4 data sheet p.89)")
    say()

    say("== The weakest USB-C source and cable the specification allows (4.75 V falling to 4.0 V at 3 A)")
    for amps in (alone, i_max):
        v_in = USB_V[0] - USB_R * amps
        v_sys = v_in - MUX_RON * amps
        rule("PASS" if v_sys > need else "FAIL", "T11", f"{amps:.2f} A: {v_in:.2f} V at the receptacle, {v_sys:.2f} V on 5V_SYS behind the mux's "
             f"{MUX_RON * 1e3:.0f} mOhm, {ref33} needs {need:.2f} V" + (f"; {v_sys - ACC_RON * acc[2]:.2f} V on V_ACC behind U9's "
             f"{ACC_RON * 1e3:.0f} mOhm at its highest limit" if amps == i_max else "") + " (copper of check_power not counted)")
    say()

    say("== Accessory switch U9 and loss of power")
    c_soft = acc[0] * ACC_TR / 5.0 - cacc_b
    rule("INFO", "T8", f"V_ACC limit {acc[0] * 1e3:.0f} / {acc[1] * 1e3:.0f} / {acc[2] * 1e3:.0f} mA: an accessory may bring about "
         f"{c_soft * 1e6:.0f} uF before U9 limits at turn-on, about {acc[0] * ACC_DEGLITCH / 5.0 * 1e6:.0f} uF before it reports a fault "
         f"({ACC_DEGLITCH * 1e3:.1f} ms typ); the limit current is inside T5 (tps2553 p.6, p.16-17)")
    r_sup, r_up, c_en = one("R", "SUP_RESET_N", "P4_EN"), one("R", "3V3", "P4_EN"), one("C", "P4_EN")
    v_low = r_sup / (r_sup + r_up)                  # of 3V3, while the supervisor holds its output low
    rule("PASS" if v_low < VIL_NRST else "FAIL", "T9", f"P4_EN held at {v_low:.2f} x 3V3 by the supervisor through {r_sup / 1e3:g} k against the "
         f"{r_up / 1e3:g} k pull-up: reset needs under {VIL_NRST} x (P4 data sheet p.90)")
    t_rst = SUP_TPD + r_sup * r_up / (r_sup + r_up) * c_en * math.log((1 - v_low) / (VIL_NRST - v_low))
    rule("INFO", "T9", f"3V3 lost: P4_EN reaches the reset level {t_rst * 1e3:.1f} ms after 3V3 passes {SUP_VIT:.4f} V; at 1 A the rail's "
         f"{c33_b * 1e6:.1f} uF fall 1 V in {c33_b * 1e6:.0f} us, so the P4's own brown-out detector acts first (P4 data sheet section 4.1.4.15)")
    say()
    say("Summary: " + ", ".join(f"{count.get(s, 0)} {s}" for s in ("PASS", "FAIL", "WARN", "INFO"))
        + ". Not covered: converter loop stability, contact bounce, the capacitors over temperature and age, a source outside "
          "the USB Type-C specification. Measure on the prototype.")
    if args.report:
        pathlib.Path(args.report).write_text("\n".join(out) + "\n")
    return 1 if count.get("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
