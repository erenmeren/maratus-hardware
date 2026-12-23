#!/usr/bin/env python3
"""Where the Core board gets warm: a steady-state heat map of the board. An ASSUMED SCENARIO, not a measurement.

The board is a thin plate: heat spreads sideways through its copper (every layer's copper as saved in the file,
plus the laminate), and every square millimetre gives heat to the air inside the housing through both faces. The
parts of POWER put their watts in over their own outline. Printed: how much warmer than the inside air the board is
under each of those parts and under the parts of WATCH, and the board's mean.

What this is good for: which spots are the warm ones, how far the heat of a converter reaches, whether the crystal
sits in it. What it cannot tell: any absolute temperature. The inside air's own rise over the room is not in it
(the panel's backlight, 0.74 W right above the board, heats that air), the watts of the P4 and the C5 module are
guesses, and the film coefficient H is a textbook value for still air. A thermal camera on the first prototype
decides.

After the map comes a housing estimate over the room: the board and the panel as one temperature each, joined
by the air gaps (too thin for the air to move: conduction and radiation) and cooled through the floor and the
panel's front by a still-air film and radiation. Material values and emissivity are ASSUMED; the side walls and
a Dock behind the body are left out. Only its size matters: tens of kelvin, not a few.

Run from the repo root:  python3 tools/check_thermal.py [board.kicad_pcb] [--report FILE] [--png FILE]
                         out/tools/cadenv/bin/python tools/check_thermal.py --selftest
Two stages like tools/check_power.py: python3 (pcbnew) reads the board, out/tools/cadenv/bin/python solves.
"""
import argparse
import json
import math
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_power  # noqa: E402

ROOT, OUT, SOLVER, LAYERS = check_power.ROOT, check_power.OUT, check_power.SOLVER, check_power.LAYERS
K_CU, K_FR4 = 390.0, 0.3    # W/(m K): copper; FR-4 in the plane (typical figures, not the fabricator's)
BOARD_T = 1.20              # mm, nominal Rev E finished board. Thin-plate approximation.
H = 5.0                     # W/(m2 K) from each face to the air inside: ASSUMED, still air in a closed housing
STEP = 0.25                 # mm

SPEC = "Illustrative 0.65 A case"
# part -> (watts, where the figure comes from). ASSUMED marks a guess.
POWER = {
    "U1": (0.533, "ASSUMED: P4 0.50 W plus 10 mA IO under load; its data sheet's idle figure is 15 to 56 mA at 3.3 V"),
    "U2": (0.30, "ASSUMED mean of the C5 module; 403 mA at 3.3 V only while it transmits"),
    "U17": (.102, "TPS7A20, 60 mA PHY+IO at 5 V, neglecting quiescent current"),
    "U7": (0.15, "IP101G data sheet p.7, about 150 mW"),
    "U13": (0.145, f"{SPEC}: 2.15 W typical through the 3.3 V converter at about 93 % (tps62130 p.20, ESTIMATE); all but the coil's share in the chip"),
    "L101": (0.016, "as U13: the coil's DC loss, 0.65 A in 38.7 mOhm (coilcraft_xal4020.pdf p.1); its core loss is not known"),
    "U8": (0.09, "backlight boost: 0.74 W of LEDs (18.6 V, 40 mA) at an ASSUMED 80 %, 0.19 W lost, about half in the chip"),
    "L401": (0.07, "as U8: inductor"),
    "D401": (0.02, "as U8: diode, about 0.45 V at 40 mA"),
    "U4": (0.04, "core converter: ASSUMED 0.4 W of core power at 90 %"),
    "R409": (0.01, "backlight sense resistor: 0.2 V at 40 mA"),
}
# The 3.3 V converter U13: 2.15 W is 0.65 A at 3.3 V; tps62130.pdf p.20 Figures 9-10 and 9-11 (read off the graphs) give
# about 94 to 95 % at 5 V and 0.65 A, less at higher inputs: 93 % taken for 5V_SYS up to 6 V (ESTIMATE), 0.16 W lost.
WATCH = ["Y1", "Y2", "U3", "J2", "U6", "U9", "U19"]       # crystals, flash, panel connector, 5 V parts, amplifier

# Housing estimate. Lens body, design-spec section 12: 1.6 mm floor behind the board, 1.0 mm lens on the panel.
FLOOR_T, LENS_T = 1.6, 1.0
K_AIR, K_WALL, K_PANEL = 0.026, 0.2, 0.5    # W/(m K): air; ASSUMED the body's plastic; ASSUMED the panel's stack and the lens
EPS = 0.9                                   # ASSUMED emissivity of solder mask, plastic and glass
PANEL_SRC = "KD040WXFID017.pdf p.13: backlight 18.6 V at 40 mA; p.11: logic 30 mA (IDD typical) at 3.3 V"
PANEL_W = 18.6 * 0.040 + 3.3 * 0.030
PANEL_MAX = 85.0                            # KD040WXFID017.pdf p.11: operating temperature, absolute maximum


def extract(board_path):
    import pcbnew
    b = pcbnew.LoadBoard(str(board_path))
    MM = pcbnew.ToMM
    names = {str(n).split("/")[-1] for n in b.GetNetsByName().keys() if str(n)}
    nets = check_power.extract(board_path, names)
    box = b.GetBoardEdgesBoundingBox()
    parts = {}
    for fp in b.GetFootprints():
        c = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd).BBox()
        if c.GetWidth() > 0:
            parts[fp.GetReference()] = (MM(c.GetLeft()), MM(c.GetTop()), MM(c.GetRight()), MM(c.GetBottom()))
    return {"nets": nets, "parts": parts, "outline": (MM(box.GetLeft()), MM(box.GetTop()), MM(box.GetRight()), MM(box.GetBottom()))}


def solve(cond, power, h=STEP):
    """cond: sheet conductance per cell, W/K (0 = no board there). power: W per cell. Returns the rise in K per cell."""
    import numpy as np
    import scipy.sparse as sp
    from scipy.sparse.linalg import spsolve
    ny, nx = cond.shape
    on = cond > 0
    idx = np.full((ny, nx), -1, np.int64)
    idx[on] = np.arange(int(on.sum()))
    rows, cols, vals = [], [], []
    for a, b, ca, cb in ((idx[:, :-1], idx[:, 1:], cond[:, :-1], cond[:, 1:]), (idx[:-1, :], idx[1:, :], cond[:-1, :], cond[1:, :])):
        m = (a >= 0) & (b >= 0)
        g = 2 * ca[m] * cb[m] / (ca[m] + cb[m])      # two half cells in series
        rows += [a[m], b[m], a[m], b[m]]
        cols += [b[m], a[m], a[m], b[m]]
        vals += [-g, -g, g, g]
    n = int(on.sum())
    loss = 2 * H * (h * 1e-3) ** 2                   # both faces of one cell, W/K
    rows.append(np.arange(n)), cols.append(np.arange(n)), vals.append(np.full(n, loss))
    A = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsc()
    t = np.zeros((ny, nx))
    t[on] = spsolve(A, power[on])
    return t


def housing(p_board, p_panel=None, rear_factor=1.):
    """(board, panel, rear face, front glass) in kelvin over the room for p_board watts on the board and p_panel
    in the panel (the panel's own, PANEL_W, if not given)."""
    if not 0 < rear_factor <= 1:
        raise ValueError('rear heat transfer factor')
    p_panel = PANEL_W if p_panel is None else p_panel
    import mech
    a_b, a_p = mech.PCB_W * mech.PCB_H * 1e-6, mech.PANEL_W * mech.PANEL_H * 1e-6
    rad = 4 * 5.67e-8 * 310 ** 3                                               # radiation, linear about 310 K
    gap = lambda mm: (K_AIR / (mm * 1e-3) + rad / (2 / EPS - 1)) * a_b         # W/K across an air gap over the board
    g_bp = gap(mech.PART_H + mech.GAP_PARTS_PANEL)
    film = lambda dt, mm: 1.42 * (max(dt, 0.1) / (mm * 1e-3)) ** 0.25 + EPS * rad   # vertical plate in still air
    tb = tp = rear = front = 10.0
    for _ in range(50):
        g_r = 1 / (1 / gap(mech.STANDOFF) + FLOOR_T * 1e-3 / (K_WALL * a_b) + 1 / (film(rear, mech.PCB_H) * a_b * rear_factor))
        g_f = 1 / ((mech.PANEL_T + LENS_T) * 1e-3 / (K_PANEL * a_p) + 1 / (film(front, mech.PANEL_H) * a_p))
        # board: p_board = tb g_r + (tb - tp) g_bp;  panel: (tb - tp) g_bp + p_panel = tp g_f
        det = (g_r + g_bp) * (g_bp + g_f) - g_bp ** 2
        tb, tp = (p_board * (g_bp + g_f) + g_bp * p_panel) / det, (g_bp * p_board + (g_r + g_bp) * p_panel) / det
        rear, front = tb * g_r / (film(rear, mech.PCB_H) * a_b * rear_factor), tp * g_f / (film(front, mech.PANEL_H) * a_p)
    assert abs(tb * g_r + tp * g_f - p_board - p_panel) < 1e-6                 # all the heat leaves
    return tb, tp, rear, front


def selftest():
    """A strip heated at one end is a fin: T(x) = P cosh(m (L - x)) / (m G w sinh(m L)), m = sqrt(2 H / G)."""
    import numpy as np
    G, L, w, P, h = 0.03, 60.0, 5.0, 0.2, STEP       # W/K per square, mm, mm, W
    nx, ny = int(L / h), int(w / h)
    cond, power = np.full((ny, nx), G), np.zeros((ny, nx))
    power[:, 0] = P / ny
    t = solve(cond, power)
    m = math.sqrt(2 * H / G) * 1e-3                  # per mm
    worst = 0.0
    for x in (5.0, 20.0, 50.0):
        want = P * math.cosh(m * (L - x)) / (m * G * w * math.sinh(m * L))
        got = float(t[:, int(x / h)].mean())
        worst = max(worst, abs(got / want - 1))
        print(f"fin, {x:4.0f} mm from the heated end: {got:6.2f} K, formula {want:6.2f} K, {100 * (got / want - 1):+.1f} %")
    balance = 2 * H * (h * 1e-3) ** 2 * float(t.sum()) / P
    print(f"check_thermal.py self-test: worst deviation {100 * worst:.1f} %, heat given off / heat put in = {balance:.3f}")
    return max(worst, abs(balance - 1))


def run(geom, report, png):
    import numpy as np
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = geom["outline"]
    h, SS = STEP, 4
    nx, ny = math.ceil((x1 - x0) / h), math.ceil((y1 - y0) / h)
    px = lambda q: ((q[0] - x0) / h * SS, (q[1] - y0) / h * SS)

    def cover(shapes, union=False):
        img = Image.new("L", (nx * SS, ny * SS), 0)
        d = ImageDraw.Draw(img)
        for poly in shapes:
            d.polygon([px(q) for q in poly[0]], fill=1)
            for hole in poly[1:]:
                d.polygon([px(q) for q in hole], fill=0)
        return np.asarray(img, dtype=np.float32).reshape(ny, SS, nx, SS).mean(axis=(1, 3))

    def track(xa, ya, xb, yb, w):
        ang = math.atan2(yb - ya, xb - xa)
        ox, oy = -math.sin(ang) * w / 2, math.cos(ang) * w / 2
        return [[(xa + ox, ya + oy), (xb + ox, yb + oy), (xb - ox, yb - oy), (xa - ox, ya - oy)]]

    board = cover([[[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]]) > 0.5     # the tab and the corners are not cut out
    cond = np.zeros((ny, nx))
    share = {}
    for layer, (thick, _) in LAYERS.items():
        c = np.zeros((ny, nx), np.float32)
        for net in geom["nets"].values():
            fills = net["zones"].get(layer, [])
            if fills:                                   # one fractured outline per fill: even-odd, drawn on its own
                for poly in fills:
                    c = np.maximum(c, cover([poly]))
            small = [track(*t[1:]) for t in net["tracks"] if t[0] == layer]
            small += [poly for p in net["pads"] for poly in p["polys"].get(layer, [])]
            if small:
                c = np.maximum(c, np.minimum(1, cover(small)))
        share[layer] = float(c[board].mean())
        cond += K_CU * thick * 1e-3 * c
    cond += K_FR4 * BOARD_T * 1e-3
    cond[~board] = 0
    power = np.zeros((ny, nx))
    cells = lambda box: (slice(max(0, int((box[1] - y0) / h)), min(ny, math.ceil((box[3] - y0) / h))),
                         slice(max(0, int((box[0] - x0) / h)), min(nx, math.ceil((box[2] - x0) / h))))
    heat = POWER.copy()
    if geom.get("stress"):
        # Simultaneous sustained dissipation assumptions. A thermal sensitivity
        # case, not chip power limits or a claim about TX duty or available power.
        heat.update({
            "U1": (.966, "ASSUMED 0.90 W plus 20 mA of IO at 3.3 V"),
            "U2": (.75, "ASSUMED average C5 dissipation during repeated transmissions"),
            "U3": (.05, "ASSUMED external flash activity"),
            "U17": (.156, "TPS7A20, 80 mA PHY+IO at 5.25 V"),
            "U7": (.198, "3.3 V at assumed 60 mA"),
            "U4": (.10, "0.90 W out, assumed 90% efficiency"),
            "U6": (.10, "1 A through Core TPS2121 at assumed 100 mOhm"),
            "L101": (.0387, "DCR at 1 A, core loss omitted"),
            "U13": (3.3*(1/.90-1)-.0387, "1 A at 3.3 V and assumed 90% efficiency, excluding L101"),
        })
    missing = [r for r in heat if r not in geom["parts"]]
    for ref, (watts, _) in heat.items():
        if ref in geom["parts"]:
            s = cells(geom["parts"][ref])
            power[s] += watts / power[s].size
    t = solve(cond, power)
    out = []
    say = lambda s="": (print(s), out.append(s))
    total = sum(w for r, (w, _) in heat.items() if r not in missing)
    say(f"Heat map of {geom['board']} (file date {geom['date']}): an ASSUMED SCENARIO, not a measurement")
    say(f"Self-test of the method (a fin with a known answer): worst deviation {geom['selftest']:.1f} %")
    say(f"Board as a plate, {STEP} mm grid; each face gives {H:g} W/(m2 K) to the air inside (ASSUMED); copper {K_CU:g}, laminate {K_FR4:g} W/(m K)")
    say("Copper share of the board area: " + ", ".join(f"{l} {100 * v:.0f} %" for l, v in share.items()))
    say(f"Heat put in: {total:.2f} W on the board. The panel's backlight (0.74 W) and logic are not on the board and not in the map.")
    say("The map's figures are kelvin ABOVE THE AIR INSIDE THE HOUSING; the housing estimate at the end is over the room.")
    say()
    say(f"INFO      board: mean {t[board].mean():.1f} K, highest {t.max():.1f} K at ({x0 + (np.unravel_index(t.argmax(), t.shape)[1] + 0.5) * h:.1f}, "
        f"{y0 + (np.unravel_index(t.argmax(), t.shape)[0] + 0.5) * h:.1f})")
    for ref, (watts, why) in heat.items():
        if ref in missing:
            say(f"INFO      {ref}: not on this board")
            continue
        say(f"INFO      {ref:6s} {watts:.2f} W: {t[cells(geom['parts'][ref])].max():5.1f} K under it   ({why})")
    for ref in WATCH:
        if ref not in heat and ref in geom["parts"]:
            s = t[cells(geom["parts"][ref])]
            say(f"INFO      {ref:6s} no heat of its own: {s.max():5.1f} K under it")
    say()
    tb, tp, rear, front = housing(total)
    say(f"Housing estimate, lens body in still air, heat leaving through the floor and the panel only (ASSUMED: emissivity {EPS:g}, "
        f"plastic {K_WALL:g}, panel stack {K_PANEL:g} W/(m K)):")
    say(f"INFO      board mean {tb:.0f} K over the room, its warmest spot about {tb + t.max() - t[board].mean():.0f} K (the map's spread added)")
    say(f"INFO      panel {tp:.0f} K over the room with its own {PANEL_W:.2f} W ({PANEL_SRC})")
    say(f"INFO      outside: rear face {rear:.0f} K, front glass {front:.0f} K over the room")
    say(f"INFO      the panel is at its {PANEL_MAX:.0f} C limit in a room of {PANEL_MAX - tp:.0f} C (same page)")
    say()
    say("Not covered: the side walls, a Dock behind the body, the parts' own junction-to-board rise, anything that changes "
        "with time. The housing figures rest on assumed material values. Measure on the prototype.")
    if report:
        pathlib.Path(report).write_text("\n".join(out) + "\n")
    if png:
        v = np.clip(t / max(t.max(), 1e-9), 0, 1)
        rgb = np.stack([255 * v, 255 * (1 - np.abs(2 * v - 1)), 255 * (1 - v)], axis=-1).astype(np.uint8)
        rgb[~board] = 255
        Image.fromarray(rgb).resize((nx * 3, ny * 3), Image.NEAREST).save(png)
        print(f"picture: {png} (blue = the air's temperature, red = {t.max():.1f} K above it)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", nargs="?", default=str(ROOT / "hardware" / "core" / "maratus-core.kicad_pcb"))
    ap.add_argument("--report")
    ap.add_argument("--stress", action="store_true", help="higher sustained heating scenario")
    ap.add_argument("--png")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--housing", metavar="BOARD_W[,PANEL_W]", help="only the housing estimate, for these watts")
    ap.add_argument("--solve", metavar="GEOM", help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.housing:
        watts = [float(w) for w in args.housing.split(",")]
        tb, tp, rear, front = housing(*watts)
        print(f"{watts[0]:g} W on the board, {watts[1] if len(watts) > 1 else PANEL_W:.2f} W in the panel: board {tb:.1f} K, panel {tp:.1f} K, "
              f"rear face {rear:.1f} K, front glass {front:.1f} K over the room (estimate, assumed material values)")
        return 0
    if args.selftest:
        return 0 if selftest() < 0.03 else 1
    if args.solve:
        geom = json.loads(pathlib.Path(args.solve).read_text())
        geom["selftest"] = 100 * selftest()
        print()
        run(geom, args.report, args.png)
        return 0
    import datetime
    board = pathlib.Path(args.board).resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    geom = extract(board)
    geom["stress"] = args.stress
    geom.update(board=str(board.relative_to(ROOT) if board.is_relative_to(ROOT) else board.name), date=datetime.datetime.fromtimestamp(board.stat().st_mtime).strftime("%Y-%m-%d %H:%M"))
    cache = OUT / ("thermal-stress-geom.json" if args.stress else "thermal-geom.json")
    cache.write_text(json.dumps(geom))
    cmd = [str(SOLVER), __file__, "--solve", str(cache)]
    cmd += ["--report", args.report] if args.report else []
    cmd += ["--png", args.png] if args.png else []
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    sys.exit(main())
