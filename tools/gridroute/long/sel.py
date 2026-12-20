"""python3 sel.py JOBS-ALL.json CRIT.json JOBS.json [via_cost]: the jobs of group long, from the list jobs.py
wrote.

Kept: the slow lines from the P4's ring to the far parts, and 5V_SYS to R117 and R703. Left out: the jobs on the key's
tab (D703 to SW701: y < 0, outside the router's grid; the autorouter joins them) and the 5V_SYS "jobs" at U13's PVIN
pads (joined by a wide track that islands.py does not see as touching the pad centres).
A terminal whose only pad is one of U1 is cut down to the free ends of the ring's copper outside the chip's courtyard
(the ring's exits): a route that left the exit track half-way would leave the rest of it as a dangling stub."""
import json
import sys

NETS = {"/ACC_ID_ADC", "/ACC_INT_N", "/ACC_IO1", "/ACC_IO2", "/ACC_PWR_EN", "/ACC_PWR_FLT_N", "/BUZZER_PWM",
        "/ETH_REFCLK_ALT", "/LCD_BL_PWM", "/LCD_RST_N", "/PWR_SRC_ST", "/SERVICE_BTN_N", "/USBC_CC1_SENSE",
        "/USBC_CC2_SENSE", "/VSYS_SENSE", "/p4-core/TP_GPIO1", "/p4-core/TP_GPIO20", "/p4-core/TP_GPIO21",
        "/p4-core/TP_GPIO22", "5V_SYS"}
# nets of which only the line to a test pad is a job (left to the autorouter, two of them go on In2.Cu, check_layout
# G6); the other missing connections of these nets are closed by the In4.Cu areas
TP_ONLY = {"VDD_HP": "TP201", "VDD_PSRAM": "TP203", "VDD_MIPI": "TP204", "/p4-core/VDDO_4": "TP205",
           "/p4-core/TP_GPIO53": "TP220"}
TOL = 0.02


def refs(term):
    return {it[1] for it in term["island"] if it[0] == "pad"}


def exits(term, chip):
    """The island cut down to its free track ends outside the chip's courtyard, or None if it has none."""
    isl = term["island"]
    segs = [it for it in isl if it[0] == "seg"]
    ends = [(s[1], s[2], s[3], s[6]) for s in segs] + [(s[1], s[4], s[5], s[6]) for s in segs]
    vias = [(it[1], it[2]) for it in isl if it[0] == "via"]
    free = []
    for lay, x, y, half in ends:
        if chip[0] < x < chip[2] and chip[1] < y < chip[3]:
            continue
        if sum(abs(x - a) < TOL and abs(y - b) < TOL for _, a, b, _ in ends) > 1:
            continue
        if any(abs(x - a) < TOL and abs(y - b) < TOL for a, b in vias):
            continue
        free.append(["seg", lay, x, y, x, y, half])
    return free or None


jobs = json.load(open(sys.argv[1]))
chip = json.load(open(sys.argv[2]))["CHIP"]
via = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
keep = []
for j in jobs:
    if j["net"] not in NETS and j["net"] not in TP_ONLY:
        continue
    ends = refs(j["a"]) | refs(j["b"])
    if j["net"] in TP_ONLY and TP_ONLY[j["net"]] not in ends:
        continue
    if j["net"] == "/SERVICE_BTN_N" and "SW701" in ends:
        continue
    if j["net"] == "5V_SYS" and not ends & {"R117", "R703"}:
        continue
    j["via"] = via
    note = ""
    for side in ("a", "b"):
        if refs(j[side]) == {"U1"}:         # not the ADC lines: their ring copper ends in a capacitor's pad
            cut = exits(j[side], chip)
            if cut:
                j[side] = {"island": cut}
                note += f"  {side}: exit {[(c[1], c[2], c[3]) for c in cut]}"
    keep.append(j)
    print(f"{j['name']:28s} {j['d']:6.2f} w {j['w']}{note}")
json.dump(keep, open(sys.argv[3], "w"))
print(len(keep), "jobs, via cost", via)
