#!/usr/bin/env python3
"""One panel with the Dock's two boards, for one order: base board and contact board (E8), 4 layers, 1.6 mm.

  python3 tools/dock_panel.py      # after tools/verify_revd.py -> out/fab/dock-panel/; tools/reve_cam.py packs it

The contact board lies turned over, so that every machine-placed part of both boards is on the panel's top side. Its copper
stays on the outer layers. References and nets of the contact board get the suffix K. Slots of 2 mm, tabs of 4.6 mm with five
or 3.6 mm with four 0.6 mm holes on the board's edge (JLCPCB's mouse-bite guide: 0.6 mm holes, 0.35 to 0.4 mm between them, 1.6 to 2 mm slots).
The ground copper is drawn back from the tabs' holes; compare() holds all
copper against the two boards and allows a difference only there. The panel has no schematic of its own.
"""
import csv
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile

import pcbnew as k

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAB, OUT = ROOT / "out/fab/rev-e", ROOT / "out/fab/dock-panel"
NAME = "maratus-dock-panel"
SRC = {n: ROOT / f"hardware/{n}/maratus-{n}.kicad_pcb" for n in ("dock-base", "dock-contact")}
RAIL, GAP = 7.0, 2.0
W, Y0, Y1 = 82.6, -(RAIL + GAP), 53.7 + GAP + RAIL      # the panel: x 0..W, y Y0..Y1 in the base board's frame
CX = 48.2                                               # the contact board's left edge; its top edge is at y = 0
# (x, y of the tab's middle on the slot's centre line, direction across the slot, sides that get holes: -1 / +1 along it, holes)
# The last two stand beside J2K, the only place of the contact board's narrow part without tracks and small parts at the edge.
TABS = [(7.2, -1, "y", (1,), 5), (24, 54.7, "y", (-1,), 5), (12.6, 37, "x", (1,), 5), (33, 16, "y", (1,), 5),
        (47.2, 21, "x", (-1, 1), 5), (47.2, 35, "x", (-1, 1), 5), (52, -1, "y", (1,), 5), (52, 43, "y", (-1,), 5),
        (76.7, 17, "y", (-1,), 4), (76.7, 4, "y", (1,), 4)]
FIDS = [(6, Y0 + 3.85), (W - 6, Y0 + 3.85), (11, Y1 - 3.85)]       # three, not symmetrical: one way into the machine
TOOLING = [(15, Y0 + 3.5), (W - 15, Y0 + 3.5), (20, Y1 - 3.5), (W - 15, Y1 - 3.5)]
V = lambda x, y: k.VECTOR2I(k.FromMM(x), k.FromMM(y))


def rect(x0, y0, x1, y1):
    p = k.SHAPE_POLY_SET()
    p.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        p.Append(V(x, y))
    return p


def outline(board):
    p = k.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(p, False)
    return p


def turn(item):
    """The contact board's items: turned over, its edge y = 11 to the left, its corner to (CX, 0)."""
    if isinstance(item, k.SHAPE_POLY_SET):
        item.Mirror(k.VECTOR2I(0, 0), k.FLIP_DIRECTION_LEFT_RIGHT)
        item.Rotate(k.EDA_ANGLE(-90, k.DEGREES_T), k.VECTOR2I(0, 0))
    else:
        item.Flip(k.VECTOR2I(0, 0), k.FLIP_DIRECTION_LEFT_RIGHT)
        item.Rotate(k.VECTOR2I(0, 0), k.EDA_ANGLE(-90, k.DEGREES_T))
    item.Move(V(CX + 11, 42))


def build():
    p, c = k.LoadBoard(str(SRC["dock-base"])), k.LoadBoard(str(SRC["dock-contact"]))
    boards = outline(p)
    co = outline(c)
    turn(co)
    box = co.BBox()
    assert [round(k.ToMM(v), 2) for v in (box.GetLeft(), box.GetTop(), box.GetRight(), box.GetBottom())] == [CX, 0, W, 42]
    boards.BooleanAdd(co)
    for d in list(p.GetDrawings()):
        if d.GetLayer() == k.Edge_Cuts:
            p.Delete(d)
    slots = k.SHAPE_POLY_SET(boards)
    slots.Inflate(k.FromMM(GAP), k.CORNER_STRATEGY_ROUND_ALL_CORNERS, 2000)
    slots.BooleanSubtract(boards)
    for x, y, way, sides, n in TABS:
        tab = n - 0.4
        a, b = (tab / 2, GAP / 2 + 0.001) if way == "y" else (GAP / 2 + 0.001, tab / 2)
        slots.BooleanSubtract(rect(x - a, y - b, x + a, y + b))
        for s in sides:
            z = k.ZONE(p)                                  # no ground copper within 0.55 mm of the line the tab breaks at
            z.SetIsRuleArea(True); z.SetDoNotAllowZoneFills(True)
            for no in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints):
                no(False)
            z.SetLayerSet(k.LSET.AllCuMask(4))
            a, b, deep = s * GAP / 2, s * (GAP / 2 + 0.55), tab / 2 + 0.4
            z.AddPolygon(k.VECTOR_VECTOR2I([V(x + u, y + v) if way == "y" else V(x + v, y + u) for u, v in ((-deep, a), (deep, a), (deep, b), (-deep, b))]))
            p.Add(z)
            for i in (j - (n - 1) / 2 for j in range(n)):
                hole(p, x + (i if way == "y" else s * GAP / 2), y + (s * GAP / 2 if way == "y" else i), 0.6)
    panel = rect(0, Y0, W, Y1)
    panel.BooleanSubtract(slots)
    assert panel.OutlineCount() == 1, "a piece of the panel is loose"
    for i in range(-1, panel.HoleCount(0)):
        line = panel.Outline(0) if i < 0 else panel.Hole(0, i)
        n = line.PointCount()
        for j in range(n):
            s = k.PCB_SHAPE(p, k.SHAPE_T_SEGMENT)
            s.SetStart(line.CPoint(j)); s.SetEnd(line.CPoint((j + 1) % n)); s.SetLayer(k.Edge_Cuts); s.SetWidth(k.FromMM(0.1))
            p.Add(s)
    for x, y in FIDS:
        f = k.FOOTPRINT(p)
        q = k.PAD(f)
        q.SetShape(k.PAD_SHAPE_CIRCLE); q.SetAttribute(k.PAD_ATTRIB_SMD); q.SetSize(V(1, 1))
        layers = k.LSET(); layers.AddLayer(k.F_Cu); layers.AddLayer(k.F_Mask); q.SetLayerSet(layers)
        q.SetLocalSolderMaskMargin(k.FromMM(0.5)); q.SetLocalClearance(k.FromMM(0.5))
        f.Add(q); f.SetReference(f"FID{FIDS.index((x, y)) + 1}"); place(p, f, x, y)
    for x, y in TOOLING:
        hole(p, x, y, 2.0)
    t = k.PCB_TEXT(p)
    t.SetText("DOCK + CONTACT E8"); t.SetLayer(k.F_SilkS); t.SetTextSize(V(1.2, 1.2)); t.SetTextThickness(k.FromMM(0.18))
    t.SetPosition(V((20 + W - 15) / 2, Y1 - 3.5)); p.Add(t)
    p.GetTitleBlock().SetTitle("Maratus dock panel")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{NAME}.kicad_pcb"
    k.SaveBoard(str(path), p)
    for item in [*c.GetFootprints(), *c.GetTracks(), *c.Zones(), *c.GetDrawings()]:
        if item.GetLayer() != k.Edge_Cuts:
            turn(item)
            if isinstance(item, k.FOOTPRINT):
                item.SetReference(item.GetReference() + "K")
            for q in item.Pads() if isinstance(item, k.FOOTPRINT) else [item] if isinstance(item, k.PCB_VIA) else []:
                q.SetRemoveUnconnected(True); (q.SetKeepStartEnd if isinstance(q, k.PCB_VIA) else q.SetKeepTopBottom)(True)      # no lands on the inner layers it did not have
    turned = OUT / "turned.kicad_pcb"
    k.SaveBoard(str(turned), c)
    # The turned board's items join the panel as text: a level-one block of KiCad's file is one item.
    blocks = re.findall(r"^\t\((?:footprint|segment|arc|via|zone|gr_\w+) ?.*?^\t\)\n", turned.read_text(), re.M | re.S)
    blocks = [re.sub(r'\(net "([^"]+)"\)', r'(net "\1_K")', b) for b in blocks if '(layer "Edge.Cuts")' not in b]
    text = path.read_text().rstrip()
    assert text.endswith(")")
    path.write_text(text[:-1] + "".join(blocks) + ")\n")
    for f in OUT.glob("turned.*"):
        f.unlink()
    shutil.copy(SRC["dock-base"].with_suffix(".kicad_pro"), path.with_suffix(".kicad_pro"))
    shutil.copy(SRC["dock-base"].with_suffix(".kicad_dru"), path.with_suffix(".kicad_dru"))
    drc(path, "--refill-zones", "--save-board")            # draws the ground copper back from the tabs' holes
    return path


def drc(path, *more):
    subprocess.run(["kicad-cli", "pcb", "drc", "--all-track-errors", "--severity-all", *more, "-o", str(OUT / "drc.rpt"), str(path)],
                   check=True, stdout=subprocess.DEVNULL)


def place(p, f, x, y):
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
    f.SetAttributes(k.FP_EXCLUDE_FROM_POS_FILES | k.FP_EXCLUDE_FROM_BOM | k.FP_BOARD_ONLY)
    p.Add(f)
    f.SetPosition(V(x, y))


def hole(p, x, y, d):
    f = k.FOOTPRINT(p)
    q = k.PAD(f)
    q.SetShape(k.PAD_SHAPE_CIRCLE); q.SetAttribute(k.PAD_ATTRIB_NPTH); q.SetSize(V(d, d)); q.SetDrillSize(V(d, d))
    q.SetLayerSet(k.PAD.UnplatedHoleMask())
    f.Add(q)
    place(p, f, x, y)


def copper(board, layer, keep=lambda i: True):
    out = k.SHAPE_POLY_SET()
    for i in [*board.GetTracks(), *board.Zones(), *board.GetPads()]:
        if not (isinstance(i, k.ZONE) and i.GetIsRuleArea()) and keep(i) and i.IsOnLayer(layer):
            if isinstance(i, k.ZONE):
                if i.HasFilledPolysForLayer(layer):
                    out.BooleanAdd(i.GetFilledPolysList(layer))
            elif i.FlashLayer(layer) if hasattr(i, 'FlashLayer') else True:
                if not (isinstance(i, k.PAD) and i.GetAttribute() == k.PAD_ATTRIB_NPTH):
                    i.TransformShapeToPolygon(out, layer, 0, 1000, k.ERROR_INSIDE)
    out.Simplify()
    return out


def clip(poly):
    """What of poly lies more than 0.7 mm from every tab hole's rim."""
    out = k.SHAPE_POLY_SET(poly)
    for x, y, way, sides, _ in TABS:
        for t in sides:
            cx, cy = (x, y + t * GAP / 2) if way == "y" else (x + t * GAP / 2, y)
            a, b = (3.0, 1.0) if way == "y" else (1.0, 3.0)
            out.BooleanSubtract(rect(cx - a, cy - b, cx + a, cy + b))
    return out


def sliver():
    """Ground 0.27 mm wide between the V_ACC track and the contact board's left edge, on the panel's back. The tabs' keep-outs cut it
    off from the rest of the ground, and KiCad removes copper that hangs on nothing. No current runs in it."""
    return rect(CX + .15, 5.3, CX + .5, 38)


def compare(path):
    """Copper of the saved panel against the two boards, layer by layer (area that is in one and not in the other)."""
    p, b, c = (k.LoadBoard(str(x)) for x in (path, *SRC.values()))
    for layer in (k.F_Cu, k.In1_Cu, k.In2_Cu, k.B_Cu):
        want = copper(b, layer)
        if layer in (k.F_Cu, k.B_Cu):
            other = copper(c, k.B_Cu if layer == k.F_Cu else k.F_Cu)
            turn(other)
            want.BooleanAdd(other)
        have = copper(p, layer, lambda i: not (isinstance(i, k.PAD) and i.GetParentFootprint().GetReference().startswith("FID")))
        rest = k.SHAPE_POLY_SET(want); rest.BooleanSubtract(have); more = k.SHAPE_POLY_SET(have); more.BooleanSubtract(want)
        far = clip(rest)
        if layer == k.B_Cu:
            far.BooleanSubtract(sliver())
        near = far.Area() / 1e12
        a = [x.Area() / 1e12 for x in (want, rest, more)]
        # inner layers: KiCad keeps one land, J1K.3's (ground), because it touches a ground via; 2.01 mm2
        print(f"{'PASS' if a[0] > 1 and near < 0.05 and a[2] < (0.05 if layer in (k.F_Cu, k.B_Cu) else 2.1) else 'FAIL'} {p.GetLayerName(layer)}: {a[0]:.1f} mm2 copper, "
              f"less {a[1]:.2f} mm2 at the tabs{' and in the strip beside V_ACC' if layer == k.B_Cu else ''}, {near:.4f} elsewhere, added {a[2]:.4f}")
    holes = lambda q: sorted((k.ToMM(d.GetDrillSize().x)) for d in q.GetPads() if d.GetDrillSize().x) + \
        sorted(k.ToMM(t.GetDrillValue()) for t in q.GetTracks() if isinstance(t, k.PCB_VIA))
    extra = [0.6] * sum(len(t[3]) * t[4] for t in TABS) + [2.0] * len(TOOLING)
    print("PASS" if sorted(holes(b) + holes(c) + extra) == sorted(holes(p)) else "FAIL", f"drills: {len(holes(p))}, of them {len(extra)} for tabs and tooling")


def files(path):
    cli = lambda *a: subprocess.run(["kicad-cli", *map(str, a)], check=True, stdout=subprocess.DEVNULL)
    tmp = OUT / "gerber"
    shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
    cli("pcb", "export", "gerbers", "-o", tmp, "--subtract-soldermask", "-l",
        "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts", path)
    cli("pcb", "export", "drill", "-o", f"{tmp}/", "--excellon-separate-th", path)
    with zipfile.ZipFile(OUT / f"{NAME}-gerber.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(tmp.iterdir()):
            z.write(f, f.name)
    shutil.rmtree(tmp)
    cli("pcb", "export", "ipcd356", "-o", OUT / f"{NAME}.d356", path)
    lines, fitted = {}, set()
    for name, tail in (("dock-base", ""), ("dock-contact", "K")):
        for r in csv.DictReader((FAB / f"maratus-{name}-bom.csv").open()):
            line = lines.setdefault(r["LCSC Part #"], [r["Comment"], [], r["Footprint"]])
            line[1] += [x + tail for x in r["Designator"].split(",")]
    fitted = {x for l in lines.values() for x in l[1]}
    with (OUT / f"{NAME}-bom.csv").open("w", newline="") as f:
        csv.writer(f).writerows([("Comment", "Designator", "Footprint", "LCSC Part #"), *[(m, ",".join(r), fp, n) for n, (m, r, fp) in lines.items()]])
    raw = OUT / "pos.csv"
    cli("pcb", "export", "pos", "-o", raw, "--format", "csv", "--units", "mm", "--side", "both", "--exclude-dnp", path)
    rows = [r for r in csv.DictReader(raw.open()) if r["Ref"] in fitted]
    raw.unlink()
    with (OUT / f"{NAME}-cpl.csv").open("w", newline="") as f:
        csv.writer(f).writerows([("Designator", "Mid X", "Mid Y", "Layer", "Rotation"), *[(r["Ref"], r["PosX"], r["PosY"], r["Side"], r["Rot"]) for r in rows]])
    ok = len(rows) == len(fitted) == 53 and {r["Side"] for r in rows} == {"top"}
    print("PASS" if ok else "FAIL", f"{len(rows)} placements, all on the top side, {len(lines)} BOM lines")


if __name__ == "__main__":
    board = build()
    compare(board)
    kinds = set(re.findall(r"^\[(\w+)\]", (OUT / "drc.rpt").read_text(), re.M))
    known = {"npth_inside_courtyard", "lib_footprint_issues", "lib_footprint_mismatch"}     # tab holes beside the screw holes; no library table here
    print("PASS" if kinds <= known and "Found 0 unconnected pads" in (OUT / "drc.rpt").read_text() else "FAIL", "DRC, known kinds only:", *sorted(kinds))
    files(board)
