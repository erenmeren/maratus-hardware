#!/usr/bin/env python3
"""What a layer change does to a fast pair of the Core: a 3D field calculation (openEMS, FDTD) of a cut-out of the board.

For each case of CASES all copper of the four layers inside a box is cut out of the board file (tracks, pads, zone
fills as saved, vias as solid posts) and put between the stack-up's dielectrics. The pair is cut where it runs
straight across the box's two y edges and goes on from there as two ideal strips, over a solid plane on the layer
next to theirs, into absorbing walls. Both strips at the y0 edge are driven against each other, and the calculation
gives how much of that differential wave comes back (Sdd11), how much arrives (Sdd21), how much turns into common
mode (Scd21), and how far one line lags the other, from 0.1 to 2.5 GHz. All of them are measured against the
strips' own impedance in this model, so they show the layer change alone and not the track width. Where the two
planes are different nets (ground and 3V3) nothing joins them inside the box, the board's capacitors being outside
it: there only Sdd11 and Sdd21 are to be trusted.

Pairs only. A single line driven alone (SDIO D0 through its via at the P4, tried 2026-12-01) never settled: the field
energy stayed 15 to 22 dB under its peak for an hour, with Mur or with PML side walls, and the power check refused it.

First it solves a single strip of the board's 50 ohm width against Hammerstad and Jensen's formula.

What it does not know: copper has no thickness and no loss, the laminate no loss, there is no solder mask. For
tracks as narrow as these that matters: the DSI pair reads about 130 ohm here against the 101 ohm of
tools/check_impedance.py, which has both and is the check of the width. Nor the rest of the board beyond the
box, nor the chip and the connector at the ends. INFO only: no limit is taken from a data sheet here.

Run from the repo root:  python3 tools/check_em.py [board.kicad_pcb] [--only CASE,...] [--report FILE]
It reads the board with KiCad's Python and hands the cut-out to out/tools/openems/venv/bin/python to solve
(openEMS built from source into out/tools/openems, CLAUDE.md). Five to ten minutes per case on eight cores.
"""
import argparse
import json
import math
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOLVER = ROOT / "out" / "tools" / "openems" / "venv" / "bin" / "python"
OUT = ROOT / "out" / "em"
C0, ETA0 = 299792458.0, 376.730313668
LAYERS = ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")
FMAX = 5e9                  # Hz: the pulse's upper end
FINE = 0.0125               # mm: mesh across the strips and through the prepreg (the self-test is within 1 % with it)
ALONG = 0.05                # mm: mesh along the pair
EXT = 1.5                   # mm: the ideal strips beyond the box, ending in the absorbing wall
AIR = 1.2                   # mm of air above and below the board
SIDE = 0.5                  # mm of laminate between the cut-out's copper and the side walls: copper touching a Mur wall
                            # made the calculation unstable (the field energy grew without end)
REF = {"F.Cu": "In1.Cu", "B.Cu": "In2.Cu"}      # the plane a strip runs over
# name: the pair's nets (P, N), the box x0, y0, x1, y1 in board mm, the pair's layer where it crosses y0 and where it
# crosses y1 (both lines must cross both edges straight)
CASES = {"dsi-d1-swap": (("DSI_D1_P", "DSI_D1_N"), (40.6, 30.3, 45.4, 37.1), ("F.Cu", "F.Cu"),
                         "the DSI D1 pair goes down to B.Cu through two vias, runs 2.1 mm there and comes back up"),
         "eth-tx-via": (("ETH_TX_P", "ETH_TX_N"), (65.4, 22.6, 70.2, 27.0), ("F.Cu", "B.Cu"),
                        "the Ethernet TX pair goes from F.Cu at the PHY down to B.Cu through two vias and on over the 3V3 "
                        "plane (Sdd11 and Sdd21 only: the planes are not joined inside the box)")}


def hammerstad(u, er):
    """Ohms and effective dielectric constant of a microstrip of zero thickness, width / height = u (Hammerstad and Jensen 1980)."""
    a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    eeff = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    f = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
    return ETA0 / (2 * math.pi * math.sqrt(eeff)) * math.log(f / u + math.sqrt(1 + (2 / u) ** 2)), eeff


def extract(path, nets, box, layers):
    """The cut-out as plain data: copper outlines per layer, vias, the layers' heights, the pair's four strips."""
    import re

    import pcbnew
    b = pcbnew.LoadBoard(str(path))
    mm, iu, err = pcbnew.ToMM, pcbnew.FromMM, pcbnew.FromMM(0.002)
    x0, y0, x1, y1 = box
    text = pathlib.Path(path).read_text()
    stack = re.findall(r'\(layer "([^"]+)"[^()]*(?:\([^()]*\)[^()]*)*?\(thickness ([\d.]+)\)(?:\s*\(material "[^"]*"\))?(?:\s*\(epsilon_r ([\d.]+)\))?',
                       text[text.index("(stackup"):text.index("(pad_to_mask_clearance")])
    names = [n for n, _, _ in stack]
    z = {name: -sum(float(t) for _, t, _ in stack[names.index("F.Cu") + 1:names.index(name)]) for name in LAYERS}
    eps = [float(e) for n, _, e in stack[names.index("F.Cu"):names.index("B.Cu")] if n.startswith("dielectric")]
    if len(eps) != 3:
        sys.exit(f"check_em: expected three dielectrics between F.Cu and B.Cu, found {len(eps)}")
    clip = pcbnew.SHAPE_POLY_SET()
    clip.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        clip.Append(iu(x), iu(y))
    copper = {}
    for name in LAYERS:
        lid, ps = b.GetLayerID(name), pcbnew.SHAPE_POLY_SET()
        for t in b.GetTracks():
            if t.IsOnLayer(lid):
                t.TransformShapeToPolygon(ps, lid, 0, err, pcbnew.ERROR_INSIDE)
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.IsOnLayer(lid):
                    p.TransformShapeToPolygon(ps, lid, 0, err, pcbnew.ERROR_INSIDE)
        for zone in b.Zones():
            if zone.IsOnLayer(lid) and not zone.GetIsRuleArea():
                ps.Append(zone.GetFilledPolysList(lid))
        ps.Simplify()
        ps.BooleanIntersection(clip)
        ps.Fracture()
        copper[name] = [[(mm(c.CPoint(k).x), mm(c.CPoint(k).y)) for k in range(c.PointCount())]
                        for c in (ps.Outline(i) for i in range(ps.OutlineCount()))]
    inside = lambda p: x0 <= mm(p.x) <= x1 and y0 <= mm(p.y) <= y1
    vias = [(mm(v.GetPosition().x), mm(v.GetPosition().y), mm(v.GetDrillValue()), v.GetNetname().split("/")[-1])
            for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and inside(v.GetPosition())]
    strips = []                                     # (x, width, y of the edge, +1 into the box is +y / -1, layer)
    for edge, way, layer in ((y0, 1, layers[0]), (y1, -1, layers[1])):
        for net in nets:
            hit = [(mm(t.GetStart().x), mm(t.GetWidth())) for t in b.GetTracks()
                   if t.GetClass() == "PCB_TRACK" and t.GetNetname().split("/")[-1] == net and t.GetLayerName() == layer
                   and t.GetStart().x == t.GetEnd().x and min(mm(t.GetStart().y), mm(t.GetEnd().y)) < edge - 0.1
                   and max(mm(t.GetStart().y), mm(t.GetEnd().y)) > edge + 0.1]
            if len(hit) != 1:
                sys.exit(f"check_em: {net} does not cross y = {edge} once, straight and on {layer} ({len(hit)} tracks): move the box")
            strips.append((*hit[0], edge, way, layer))
    return {"box": box, "nets": nets, "z": z, "eps": eps, "copper": copper, "vias": vias, "strips": strips}


def lines(mesh, d, at, step, ratio=1.3):
    mesh.AddLine(d, at)
    mesh.SmoothMeshLines(d, step, ratio)


def selftest(tmp):
    """A single strip of the 50 ohm width on the outer prepreg: (ohms, ohms by the formula)."""
    import numpy as np
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    h, er, w, length = 0.0994, 4.1, 0.1509, 8.0
    fdtd = openEMS(EndCriteria=1e-4, NrTS=400000)
    fdtd.SetGaussExcite(FMAX / 2, FMAX / 2)
    fdtd.SetBoundaryCond(["PML_8", "PML_8", "MUR", "MUR", "PEC", "MUR"])
    csx = ContinuousStructure()
    fdtd.SetCSX(csx)
    mesh = csx.GetGrid()
    mesh.SetDeltaUnit(1e-3)
    lines(mesh, "x", [-length / 2, 0, length / 2], 0.1)
    lines(mesh, "y", [0, w / 2 - FINE / 3, w / 2 + 2 * FINE / 3, -w / 2 + FINE / 3, -w / 2 - 2 * FINE / 3], FINE)
    lines(mesh, "y", [-AIR, AIR], 0.15)
    mesh.AddLine("z", np.linspace(0, h, round(h / FINE) + 1))
    lines(mesh, "z", [AIR], 0.15)
    csx.AddMaterial("prepreg", epsilon=er).AddBox([-length / 2, -AIR, 0], [length / 2, AIR, h])
    pec = csx.AddMetal("pec")
    port = fdtd.AddMSLPort(1, pec, [-length / 2, -w / 2, h], [0, w / 2, 0], "x", "z", excite=-1, FeedShift=1.0, MeasPlaneShift=length / 3, priority=10)
    fdtd.AddMSLPort(2, pec, [length / 2, -w / 2, h], [0, w / 2, 0], "x", "z", MeasPlaneShift=length / 3, priority=10)
    fdtd.Run(str(tmp), cleanup=True, verbose=0)
    port.CalcPort(str(tmp), np.array([1e9]))
    return float(abs(port.Z_ref[0])), hammerstad(w / h, er)[0]


def solve(geo, tmp):
    """Runs one cut-out. Returns the frequencies and Sdd11, Sdd21, Scd21 (complex), the pair's ohms at both ends, the lag
    in seconds, the cells."""
    import numpy as np
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    x0, y0, x1, y1 = geo["box"]
    z, strips = geo["z"], geo["strips"]
    fdtd = openEMS(EndCriteria=1e-4, NrTS=600000)
    # a pulse with next to nothing at 0 Hz: with one centred on FMAX / 2 the copper islands kept a static charge and
    # the field energy never fell under the end criterion
    fdtd.SetGaussExcite(0.6 * FMAX, 0.4 * FMAX)
    fdtd.SetBoundaryCond(["MUR", "MUR", "PML_8", "PML_8", "MUR", "MUR"])
    csx = ContinuousStructure()
    fdtd.SetCSX(csx)
    mesh = csx.GetGrid()
    mesh.SetDeltaUnit(1e-3)
    busy = [s[0] for s in strips] + [v[0] for v in geo["vias"] if v[3] in geo["nets"]]
    mesh.AddLine("x", np.arange(min(busy) - 0.35, max(busy) + 0.35, FINE))
    lines(mesh, "x", [x0 - SIDE, x1 + SIDE], 0.1)
    mesh.AddLine("y", np.arange(y0 - EXT, y1 + EXT + ALONG / 2, ALONG))
    for a, b in zip(LAYERS, LAYERS[1:]):
        gap = z[a] - z[b]
        lines(mesh, "z", list(np.linspace(z[b], z[a], round(gap / FINE) + 1)) if gap < 0.2 else [z[a], z[b]], 0.08)
    lines(mesh, "z", [z["F.Cu"] + AIR, z["B.Cu"] - AIR], 0.15)
    for (a, b), er in zip(zip(LAYERS, LAYERS[1:]), geo["eps"]):
        csx.AddMaterial(f"under {a}", epsilon=er).AddBox([x0 - SIDE, y0 - EXT, z[b]], [x1 + SIDE, y1 + EXT, z[a]])
    pec = csx.AddMetal("copper")
    for name, outlines in geo["copper"].items():
        for o in outlines:
            pec.AddPolygon([[p[0] for p in o], [p[1] for p in o]], "z", z[name], priority=10)
    for x, y, drill, _ in geo["vias"]:
        pec.AddCylinder([x, y, z["B.Cu"]], [x, y, z["F.Cu"]], drill / 2, priority=10)
    for _, _, edge, way, layer in strips[::2]:          # a solid plane next to the ideal strips
        pec.AddBox([x0, edge - way * EXT, z[REF[layer]]], [x1, edge, z[REF[layer]]], priority=10)
    ports = [fdtd.AddMSLPort(n + 1, pec, [x - w / 2, edge - way * EXT, z[layer]], [x + w / 2, edge, z[REF[layer]]], "y", "z",
                             excite=(1, -1)[n] if way == 1 else 0, FeedShift=8 * ALONG + 0.2, MeasPlaneShift=EXT - 0.3, priority=10)
             for n, (x, w, edge, way, layer) in enumerate(strips)]
    fdtd.Run(str(tmp), cleanup=True, verbose=0)
    f = np.linspace(1e8, FMAX / 2, 49)
    for p in ports:
        p.CalcPort(str(tmp), f)
        # each strip's own impedance is read from 1 GHz up: below that the short strip cannot tell it (it drifted from
        # 131 to 112 ohm at 0.3 GHz, which showed as a reflection that is not there)
        p.CalcPort(str(tmp), f, ref_impedance=float(np.median(np.abs(p.Z_ref[f >= 1e9]))))
    a = [p.uf_inc / np.sqrt(p.Z_ref) for p in ports]
    b = [p.uf_ref / np.sqrt(p.Z_ref) for p in ports]
    power = sum(np.abs(v) ** 2 for v in b) / (np.abs(a[0]) ** 2 + np.abs(a[1]) ** 2)
    if not np.all(np.isfinite(power)) or power.max() > 1.03:
        sys.exit(f"check_em: more power comes out than goes in (up to {power.max():.3g} times): the calculation is unstable or its ports are wrong")
    drive = a[0] - a[1]
    lag = (np.unwrap(np.angle(b[2])) - np.unwrap(np.angle(-b[3]))) / (2 * np.pi * f)
    return (f, (b[0] - b[1]) / drive, (b[2] - b[3]) / drive, (b[2] + b[3]) / drive,
            (ports[0].Z_ref + ports[1].Z_ref, ports[2].Z_ref + ports[3].Z_ref), lag, int(np.prod([len(mesh.GetLines(d)) for d in "xyz"])))


def solver(args):
    """Stage 2, under SOLVER: the self-test, then every cut-out of the job file. Prints the report's lines."""
    import numpy as np
    job = json.loads(pathlib.Path(args.solve).read_text())
    db = lambda v: 20 * np.log10(np.maximum(np.abs(v), 1e-9))
    got, want = selftest(OUT / "run")
    print(f"method      a strip of 0.1509 mm on 0.0994 mm prepreg, no thickness, at 1 GHz: {got:.2f} ohm, formula {want:.2f} ohm, "
          f"{100 * (got / want - 1):+.1f} %")
    if abs(got / want - 1) > 0.02:
        sys.exit("check_em: the solver does not give the formula's impedance")
    print()
    for name, geo in job.items():
        f, sdd11, sdd21, scd21, ohms, lag, cells = solve(geo, OUT / "run")
        print(f"== {name}: {geo['what']}")
        np.savetxt(OUT / f"{name}.csv", np.column_stack([f, db(sdd11), db(sdd21), db(scd21), lag * 1e12]), delimiter=",", fmt="%.6g",
                   header="Hz,Sdd11 dB,Sdd21 dB,Scd21 dB,lag ps", comments="")
        print(f"INFO      E1  cut-out {geo['box'][2] - geo['box'][0]:.1f} x {geo['box'][3] - geo['box'][1]:.1f} mm, {len(geo['vias'])} vias, "
              f"{cells / 1e6:.2f} million cells; the pair itself reads {ohms[0]:.0f} ohm at the driven end and {ohms[1]:.0f} ohm at the "
              "far end (no mask, no copper thickness: not the real figures)")
        for top in (0.5e9, 1.0e9, 2.5e9):
            k = f <= top
            lost = 1 - np.abs(sdd11[k]) ** 2 - np.abs(sdd21[k]) ** 2
            print(f"INFO      E2  up to {top / 1e9:g} GHz: comes back {db(sdd11[k]).max():.1f} dB ({100 * np.abs(sdd11[k]).max():.1f} % of the "
                  f"wave), arrives {db(sdd21[k]).min():.2f} dB, turns into common mode {db(scd21[k]).max():.1f} dB, "
                  f"{100 * lost.max():.1f} % of the power goes elsewhere")
        print(f"INFO      E3  N arrives {np.median(lag) * 1e12:+.1f} ps after P inside the cut-out (median over the band; table in "
              f"out/em/{name}.csv)")
        print()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", nargs="?", default=str(ROOT / "hardware/core/maratus-core.kicad_pcb"))
    ap.add_argument("--only")
    ap.add_argument("--report")
    ap.add_argument("--solve", help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.solve:
        return solver(args)
    if not SOLVER.exists():
        sys.exit(f"check_em: {SOLVER.relative_to(ROOT)} is missing: build openEMS first (CLAUDE.md, Toolchain)")
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = args.only.split(",") if args.only else list(CASES)
    job = {name: {**extract(args.board, nets, box, layers), "what": what} for name, (nets, box, layers, what) in CASES.items() if name in wanted}
    (OUT / "job.json").write_text(json.dumps(job))
    board = pathlib.Path(args.board).resolve()
    head = (f"Layer changes in 3D, {board.relative_to(ROOT) if board.is_relative_to(ROOT) else board}: an openEMS field calculation of "
            "cut-outs, lossless, a calculation")
    print(head, flush=True)
    env = {**os.environ, "PATH": f"{SOLVER.parent.parent.parent / 'bin'}:{os.environ['PATH']}"}
    run = subprocess.run([str(SOLVER), __file__, "--solve", str(OUT / "job.json")], env=env, stdout=subprocess.PIPE, text=True)
    body = "\n".join(line for line in run.stdout.splitlines() if not line.startswith((" ", "Create", "Run", "Time", "Speed", "---", "Used", "Warning")))
    tail = ("Summary: " + (f"{body.count('== ')} cut-outs solved" if run.returncode == 0 else "the solver stopped") +
            ". Not covered: loss, copper thickness, solder mask, the board beyond the box, the parts at both ends. "
            "An eye diagram on the prototype is the proof.")
    print(body + "\n" + tail)
    if args.report:
        pathlib.Path(args.report).write_text(f"{head}\n{body}\n{tail}\n")
    sys.exit(run.returncode)


if __name__ == "__main__":
    main()
