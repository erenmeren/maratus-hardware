#!/usr/bin/env python3
"""Maratus Core PCB generator (draft layout). Run `python3 tools/sch.py gen` first.

  python3 tools/pcb.py place   netlist -> hardware/core/maratus-core.kicad_pcb: outline, footprints, nets,
                               scripted placement, inner planes, rules. Also writes out/pcb/maratus-core.dsn
  python3 tools/pcb.py route   Freerouting on the DSN, imports the session, adds outer GND pours, fills zones
  python3 tools/pcb.py finish  second Freerouting session on the routed board, for the last few connections;
                               `finish 12 free` also lets it put vias under the P4 (see tune_dsn)
  python3 tools/pcb.py fab     Gerbers, drill files, position file, STEP model and renders

Every part has a fixed position: FIXED here (the parts whose place the housing gives) and PLACE of the groups in
tools/critical.py (all other parts). A part that had none would go to the nearest
free spot next to the IC pin it connects to. The critical nets are drawn by tools/critical.py before the autorouter
runs and stay locked; the autorouter does the rest.
`python3 tools/check_layout.py` measures the result against the layout rules. Still a draft: not reviewed by a
layout engineer, not a design to order.
KiCad's top side (F.Cu) faces the display: the parts sit there. The rear contacts, the user key and its ESD diode
are on the back, which faces the housing floor.
"""
import collections
import importlib
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys

import numpy as np
import pcbnew

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import critical  # noqa: E402
import mech  # noqa: E402
import route  # noqa: E402
import sch  # noqa: E402

PCB = sch.CORE / f"{sch.PROJECT}.kicad_pcb"
OUT = sch.ROOT / "out" / "pcb"
# Freerouting 2.5.0 needs Java 25: a local runtime in out/tools/jre25 (Temurin), the system Java is 21.
JAVA = sch.ROOT / "out" / "tools" / "jre25" / "bin" / "java"
JAR = sch.ROOT / "out" / "tools" / "freerouting-2.5.0.jar"
MM, IU = pcbnew.ToMM, pcbnew.FromMM
W, H = mech.PCB_W, mech.PCB_H

# ref -> (x, y, rotation): the parts whose place the housing gives. Every other
# part has its place in a group of tools/critical.py (PLACE of tools/crit/*.py); a part that has none is placed
# automatically.
FIXED = {
    # Panel connector, opening to the north (the tail comes back to it after its second fold, mech.FFC_MOUTH_Y):
    # the FH34SRJ's body front is 3.03 mm in front of the footprint origin, the middle of its contact row.
    "J2": (mech.LCD_TAIL_X, mech.FFC_MOUTH_Y + 3.03, 180),
    "J1": (mech.USB_X, None, 0),  # y from the footprint's "PCB Edge" line
    # Back side, long axis horizontal (owner, 2026-11-14), near the bottom edge. Seen from the front: row a on top,
    # pad 1 on the right. Only its middle 13.5 mm is under the LCD tail; KEEPOUT keeps parts off the rest.
    "P1": (*mech.REAR_PADS, 0),
    # User key on the back under the round key in the rear face (owner, 2026-12-12; mech.USER_KEY): KMR231G, its
    # ground pad towards the board's middle, so that its pads stay 0.7 mm inside the top edge. Its ESD diode beside it,
    # towards the board's middle, its SERVICE_BTN_N pad towards the switch.
    "SW701": (*mech.USER_KEY, 180),
    "D703": (mech.USER_KEY[0] + 4.5, 1.0, 180),
    "BZ701": (*mech.BUZZER, 0),
}
# For parts that are placed automatically; empty, as every part has a fixed place.
NEAR = {}   # ref -> part: placed next to this part, not next to the biggest one on its nets
LAST = {}   # ref -> (x, y): only on a plane, no net to follow: after everything else, the free spot nearest to this point
BACK = {"P1", "SW701", "D703"}    # footprints on B.Cu, the side that faces the housing floor
# The open-source-hardware mark (owner, 2026-11-15: anyone who wants may build the Core), on the back's silkscreen,
# in the bottom left seen from the front (x 5 to 15, y 54 to 62): none of the back's pads is there. KiCad's own
# footprint: footprint, x, y.
LOGO = ("Symbol:OSHW-Logo2_9.8x8mm_SilkScreen", 10.0, 58.0)
# Body sizes of parts that have no 3D model on this machine (w, h, height in mm), for the 3D views only.
# Buzzer: cmt-8504-100-smt.pdf p.1. Inductor: tps61169.pdf p.12 Table 7-2. P4 and mux heights are nominal.
NO_MODEL = {"U1": (10.0, 10.0, 0.9), "BZ701": (8.5, 8.5, 4.0), "L401": (4.0, 4.0, 1.8), "U6": (2.0, 2.5, 0.9)}
RAILS = sch.RAILS | {"GND"}
# 3V3 and GND are planes: their pads only need a short default-width stub to a via.
POWER_NETS = {"5V_SYS", "VIN", "VBUS", "V_ACC", "VDD_HP", "VDD_FLASH", "VDD_PSRAM", "VDD_MIPI",
              "BUCK3V3_SW", "VDD_HP_SW", "BL_SW", "LED_A", "LED_K", "BUZZER_P", "BUZZER_N"}
# No parts here (x0, y0, x1, y1): the panel's tail lying over the board (its stiffener north of J2's opening), screw
# heads, the rear pads (their tails come through on the part side; a part above them finds no room for its vias).
# cmd_place adds the tracks of the critical nets (route.Plan.keepouts). The strip below J2 (x 30.25..43.75 from
# y 52.5) is open to parts: the Startek tail's first run lies on the panel's back (tools/enclosure.py measures what
# stands under it), and the USB-C pair and D701 use the strip.
KEEPOUT = [(mech.LCD_TAIL_X - 6.0, mech.FFC_MOUTH_Y - 3.0, mech.LCD_TAIL_X + 6.0, mech.FFC_MOUTH_Y),
           *[(x - 3.0, y - 3.0, x + 3.0, y + 3.0) for x, y in mech.HOLES],
           (mech.REAR_PADS[0] - mech.REAR_PADS_SIZE[0] / 2 - 0.3, mech.REAR_PADS[1] - mech.REAR_PADS_SIZE[1] / 2 - 0.3,
            mech.REAR_PADS[0] + mech.REAR_PADS_SIZE[0] / 2 + 0.3, mech.REAR_PADS[1] + mech.REAR_PADS_SIZE[1] / 2 + 0.3)]
EDGE = 0.8      # parts stay this far inside the outline
STRICT_FIXED = True     # tools/dock_pcb.py turns this off: its spring pins sit closer than the placer's margins
LIBS = {**sch.FP_LIBS}


def P(x, y):
    return pcbnew.VECTOR2I(IU(x), IU(y))


def short(net):
    return net.rsplit("/", 1)[-1]


# ---------- netlist ----------

def read_netlist():
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "core.net"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "-o", str(path),
                    str(sch.CORE / f"{sch.PROJECT}.kicad_sch")], check=True, stdout=subprocess.DEVNULL)
    tree = sch.parse(path.read_text())
    one = lambda node, key: sch.uq(sch.kids(node, key)[0][1])
    comps = {}
    for c in sch.kids(sch.kids(tree, "components")[0], "comp"):
        sp = sch.kids(c, "sheetpath")[0]
        props = {one(p, "name"): (one(p, "value") if sch.kids(p, "value") and len(sch.kids(p, "value")[0]) > 1 else "")
                 for p in sch.kids(c, "property")}
        fields = {one(f, "name"): (sch.uq(f[2]) if len(f) > 2 else "") for f in sch.kids(sch.kids(c, "fields")[0], "field")}
        comps[one(c, "ref")] = dict(value=one(c, "value"), fp=one(c, "footprint"), path=one(sp, "tstamps") + one(c, "tstamps"),
                                    sheet=props.get("Sheetname", ""), sheetfile=props.get("Sheetfile", ""),
                                    fields=fields, dnp="dnp" in props)
    nets = {}
    for n in sch.kids(sch.kids(tree, "nets")[0], "net"):
        nets[one(n, "name")] = [(one(node, "ref"), one(node, "pin")) for node in sch.kids(n, "node")]
    return comps, nets


def sheet_groups():
    """ref -> (sheet, group number, dnp), from the same sheet descriptions tools/sch.py renders."""
    info = {}
    for name in sch.SHEETS:
        sheet, group = sch.Sheet(name), 0
        importlib.import_module(f"sheets.{name.replace('-', '_')}").build(sheet)
        for kind, item in sheet.items:
            if kind == "group":
                group += 1
            elif kind == "part":
                info[item["ref"]] = (name, group, item["dnp"])
    return info


def decoupling():
    """{capacitor: P4 pad} from the p4-core sheet, whose decoupling rows read "... pad N: ...": the capacitors of a
    row belong to that pad of U1 and are placed at it before anything else."""
    sheet, out, pad = sch.Sheet("p4-core"), {}, None
    importlib.import_module("sheets.p4_core").build(sheet)
    for kind, item in sheet.items:
        if kind == "group":
            pad = None
        elif kind == "part" and item["ref"].startswith("C"):
            m = re.search(r"pad (\d+)", item["src"])
            pad = m.group(1) if m else None if item["src"] else pad
            if pad:
                out[item["ref"]] = pad
    return out


# ---------- board ----------

def load_footprint(fpid):
    lib, name = fpid.split(":", 1)
    fp = pcbnew.FootprintLoad(str(LIBS.get(lib, sch.KICAD_FP / f"{lib}.pretty")), name)
    if fp is None:
        raise SystemExit(f"footprint {fpid} not found")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def geometry(fp):
    """{rotation: (courtyard box, {pad number: [(x, y), ...]})} with the footprint at the origin."""
    out = {}
    for rot in (0, 90, 180, 270):
        fp.SetPosition(P(0, 0))
        fp.SetOrientationDegrees(rot)
        boxes = [g.GetBoundingBox() for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.F_CrtYd] \
            or [p.GetBoundingBox() for p in fp.Pads()]
        box = (MM(min(b.GetLeft() for b in boxes)), MM(min(b.GetTop() for b in boxes)),
               MM(max(b.GetRight() for b in boxes)), MM(max(b.GetBottom() for b in boxes)))
        pads = collections.defaultdict(list)
        for p in fp.Pads():
            pads[p.GetNumber()].append((MM(p.GetPosition().x), MM(p.GetPosition().y)))
        out[rot] = (box, dict(pads))
    return out


def outline(board):
    r = mech.PCB_R
    tw, tl = mech.USB_TAB       # the tab under the USB-C receptacle, in the bottom edge
    kx0, ky0, kx1 = mech.KEY_TAB  # the tab under the user key, in the top edge
    pts = [(r, 0), (kx0, 0), (kx0, ky0), (kx1, ky0), (kx1, 0), (W - r, 0), "arc", (W, r), (W, H - r), "arc", (W - r, H),
           (mech.USB_X + tw / 2, H), (mech.USB_X + tw / 2, H + tl), (mech.USB_X - tw / 2, H + tl), (mech.USB_X - tw / 2, H),
           (r, H), "arc", (0, H - r), (0, r), "arc", (r, 0)]
    corners = iter([(W - r, r), (W - r, H - r), (r, H - r), (r, r)])
    prev = pts[0]
    for i, p in enumerate(pts[1:], 1):
        if p == "arc":
            continue
        s = pcbnew.PCB_SHAPE(board)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(IU(0.1))
        if pts[i - 1] == "arc":
            cx, cy = next(corners)
            ang = math.atan2((prev[1] + p[1]) / 2 - cy, (prev[0] + p[0]) / 2 - cx)
            s.SetShape(pcbnew.SHAPE_T_ARC)
            s.SetArcGeometry(P(*prev), P(cx + r * math.cos(ang), cy + r * math.sin(ang)), P(*p))
        else:
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(P(*prev))
            s.SetEnd(P(*p))
        board.Add(s)
        prev = p


def zone(board, net, layer, box=None, priority=0, name="", polys=None):
    """A copper area or rule area: a box, or the union of `polys` (lists of points), which must be in one piece."""
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    if net:
        z.SetNet(board.FindNet(net))
    x0, y0, x1, y1 = box or (0, mech.KEY_TAB[1], W, H)    # the fill keeps to the outline: this takes in the key's tab
    union = pcbnew.SHAPE_POLY_SET()
    for pts in polys or [((x0, y0), (x1, y0), (x1, y1), (x0, y1))]:
        one = pcbnew.SHAPE_POLY_SET()
        one.NewOutline()
        for x, y in pts:
            one.Append(IU(x), IU(y))
        union.BooleanAdd(one)
    assert union.OutlineCount() == 1 and union.HoleCount(0) == 0, name
    z.Outline().AddOutline(pcbnew.SHAPE_LINE_CHAIN(union.COutline(0)))
    z.SetAssignedPriority(priority)
    z.SetZoneName(name)
    z.SetLocalClearance(IU(0.2))
    z.SetMinThickness(IU(0.2))
    z.SetThermalReliefGap(IU(0.2))
    z.SetThermalReliefSpokeWidth(IU(0.3))
    board.Add(z)
    return z


# JLCPCB JLC06121H-3313 (6 layers, 1.2 mm nominal, 1.14 mm of copper and laminate; JLCPCB's default six-layer build
# at this thickness, no extra charge), layer by layer from JLCPCB's stack-up list, read 2026-12-13:
# docs/reference/jlcpcb_stackups_6layer_1.2mm.json. The outer prepreg is 3313, 0.0994 mm. Dielectric constants: JLCPCB's
# impedance page, read 2026-11-16 (docs/layout-brief.md). Loss tangents are KiCad's default, not a figure of JLCPCB.
# Layers (critical.GND_PLANES, INNER, SUPPLY): F.Cu parts and signals, In1.Cu GND, In2.Cu inner signals between two
# ground planes, In3.Cu GND, In4.Cu 3V3 with the VDD_HP area, B.Cu signals.
# pcbnew's Python module cannot set a stack-up, so cmd_place writes this into the saved file.
STACKUP = '''\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1) (loss_tangent 0.02))
\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 2" (type "core") (thickness 0.35) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.1088) (material "2116") (epsilon_r 4.16) (loss_tangent 0.02))
\t\t\t(layer "In3.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 4" (type "core") (thickness 0.35) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
\t\t\t(layer "In4.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 5" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))
\t\t\t(copper_finish "None")
\t\t\t(dielectric_constraints yes)
\t\t)
'''
# Net classes of the impedance-controlled nets: name, track width, pair gap, net name patterns. Widths are
# critical.W100 / W90 / W50, the fabricator's figures for this stack-up on F.Cu and B.Cu.
CLASSES = [("MIPI_100R", critical.W100, critical.GAP, ("/DSI_*",)),
           ("ETH_100R", critical.W100, critical.GAP, ("/ETH_TX_?", "/ETH_RX_?")),
           ("USB_90R", critical.W90, critical.GAP, ("*USB*_DP", "*USB*_DN")),
           ("SDIO_50R", critical.W50, 0, ("*SDIO_*",))]


def critical_areas(board):
    """The copper areas and the router keep-outs of tools/critical.py (after critical.build())."""
    for layer, net, box in critical.ZONES:
        zone(board, net, board.GetLayerID(layer), box=box, priority=2, name=f"critical: {net}")
    for layer, box in [("B.Cu", box) for box in critical.NO_B] + [(critical.INNER, box) for box in critical.NO_IN]:
        area = zone(board, "", board.GetLayerID(layer), box=box, name="critical: no track below")
        area.SetIsRuleArea(True)
        area.SetDoNotAllowTracks(True)
        area.SetDoNotAllowVias(True)
    for layer, box in critical.NO_TRACK:
        area = zone(board, "", board.GetLayerID(layer), box=box, name="critical: no track here")
        area.SetIsRuleArea(True)
        area.SetDoNotAllowTracks(True)
        area.SetDoNotAllowVias(False)       # a new rule area rules vias out
    for layer, box in critical.NO_POUR:     # a hole in a plane: tracks and vias may stand in it
        area = zone(board, "", board.GetLayerID(layer), box=box, name="critical: no plane copper here")
        area.SetIsRuleArea(True)
        area.SetDoNotAllowZoneFills(True)
        area.SetDoNotAllowTracks(False)
        area.SetDoNotAllowVias(False)


def rules(board):
    bds = board.GetDesignSettings()
    bds.SetBoardThickness(IU(mech.PCB_T))
    bds.m_MinClearance, bds.m_TrackMinWidth = IU(0.09), IU(0.1)
    bds.m_ViasMinSize, bds.m_ViasMinAnnularWidth, bds.m_MinThroughDrill = IU(0.4), IU(0.1), IU(0.2)
    # 0.15 mm hole clearance: the USB4105 land pattern has 0.19 mm between its signal pads and locating holes
    # 0.25 mm copper to edge: the router keeps about 0.26 mm
    bds.m_HoleClearance, bds.m_HoleToHoleMin, bds.m_CopperEdgeClearance = IU(0.15), IU(0.25), IU(0.25)
    # The fabricator's widths are for a track with no copper beside it: the pours keep 0.3 mm (three times the
    # 0.0994 mm to the reference plane) from the impedance-controlled tracks.
    names = " || ".join(f"B.NetClass == '{name}'" for name, *_ in CLASSES)
    PCB.with_suffix(".kicad_dru").write_text(
        '(version 1)\n'
        '(rule "USB-C shell pads sit at the board edge by design"\n'
        '  (condition "A.Reference == \'J1\'")\n'
        '  (constraint edge_clearance (min 0.1mm)))\n'
        '(rule "pours stay off the impedance-controlled tracks"\n'
        f'  (condition "A.Type == \'Zone\' && B.Type == \'Track\' && ({names})")\n'
        '  (constraint clearance (min 0.3mm)))\n')
    ns = bds.m_NetSettings
    ns.ClearNetclasses()                 # the project file keeps the previous run's classes
    ns.ClearNetclassPatternAssignments()
    default = ns.GetDefaultNetclass()
    # Power: 0.2 mm is the widest track that enters the P4's 0.2 mm pads at 0.35 mm pitch with 0.1 mm clearance.
    # The router's automatic neck-down is off (it produced 0.095 mm tracks), so the class width must fit the pads.
    # 0.09 mm clearance, 0.1 mm tracks and 0.4 mm vias: with less, a track cannot pass a via next to a 0.35 mm
    # pitch pad, and the P4's fan-out does not complete. To be checked against the fabricator's limits.
    for nc, clearance, track, via, drill in ((default, 0.09, 0.1, 0.4, 0.2), (pcbnew.NETCLASS("Power"), 0.09, 0.2, 0.45, 0.2)):
        nc.SetClearance(IU(clearance))
        nc.SetTrackWidth(IU(track))
        nc.SetViaDiameter(IU(via))
        nc.SetViaDrill(IU(drill))
        if nc is not default:
            ns.SetNetclass(nc.GetName(), nc)
    for net in sorted(POWER_NETS):
        ns.SetNetclassPatternAssignment(f"*{net}", "Power")
    for name, width, gap, patterns in CLASSES:
        nc = pcbnew.NETCLASS(name)
        nc.SetClearance(IU(0.1))
        nc.SetTrackWidth(IU(width))
        nc.SetViaDiameter(IU(critical.VIA[0]))
        nc.SetViaDrill(IU(critical.VIA[1]))
        if gap:
            nc.SetDiffPairWidth(IU(width))
            nc.SetDiffPairGap(IU(gap))
        ns.SetNetclass(name, nc)
        for pattern in patterns:
            ns.SetNetclassPatternAssignment(pattern, name)


# ---------- placement ----------

class Placer:
    def __init__(self, comps, nets, info, geo, tight=(), at_pad=None):
        """tight: parts placed by hand that may stand close together. at_pad: {capacitor: pad of U1}, the P4's
        decoupling capacitors, placed first and nearer to the chip than anything else may come."""
        self.comps, self.nets, self.info, self.geo, self.tight = comps, nets, info, geo, set(tight)
        self.at_pad, self.halo = at_pad or {}, np.zeros((0, 4))
        self.pos, self.boxes, self.used = {}, np.zeros((0, 4)), collections.Counter()
        self.netof = {(ref, pin): net for net, nodes in nets.items() for ref, pin in nodes}
        self.npads = {ref: sum(len(v) for v in geo[ref][0][1].values()) for ref in comps}
        self.keep = np.array(KEEPOUT)

    def box(self, ref, x, y, rot):
        (x0, y0, x1, y1), m = self.geo[ref][rot][0], self.margin(ref)
        return x + x0 - m, y + y0 - m, x + x1 + m, y + y1 + m

    def margin(self, ref):
        if ref in self.tight:
            return 0.1      # placed by hand, with their tracks: only the courtyard counts
        if ref == "U1":
            return 3.0      # room for the QFN fan-out tracks and their vias
        if ref == "P1":
            return 1.5      # window in the rear housing
        return 0.5 if self.npads[ref] > 8 else 0.3    # 0.3: a via and a track fit between two 0402 parts

    def free(self, ref, x, y, rot):
        if ref in BACK:
            return True
        b = self.box(ref, x, y, rot)
        if ref not in FIXED and (b[0] < EDGE or b[1] < EDGE or b[2] > W - EDGE or b[3] > H - EDGE):
            return False
        auto = ref not in FIXED
        for rects in (self.boxes, self.keep if auto else self.keep[:0], self.halo if auto and ref not in self.at_pad else self.halo[:0]):
            if len(rects) and np.any((rects[:, 0] < b[2]) & (rects[:, 2] > b[0]) & (rects[:, 1] < b[3]) & (rects[:, 3] > b[1])):
                return False
        return True

    def put(self, ref, x, y, rot):
        self.pos[ref] = (x, y, rot)
        if ref in BACK:         # parts on the back take no room on the part side
            return
        box = self.box(ref, x, y, rot)
        if ref == "U1" and self.at_pad:     # its 3 mm fan-out area is closed to all but its decoupling capacitors,
            self.halo = np.array([box])     # which may come within 1 mm of the courtyard
            box = tuple(v + d for v, d in zip(box, (2.0, 2.0, -2.0, -2.0)))
        self.boxes = np.vstack([self.boxes, box])

    def pad_xy(self, ref, pin, k=0):
        x, y, rot = self.pos[ref]
        pts = self.geo[ref][rot][1][pin]
        px, py = pts[min(k, len(pts) - 1)]
        return x + px, y + py

    def anchor(self, ref):
        """(pin of ref, (ref, pin) to sit next to) or None while nothing it connects to is placed."""
        sheet, group, _ = self.info[ref]
        best = None
        for pin in self.geo[ref][0][1]:
            net = self.netof.get((ref, pin))
            if not net or short(net) == "GND" or net.startswith("unconnected"):
                continue
            placed = [(r, p) for r, p in self.nets[net] if r in self.pos and r != ref and NEAR.get(ref, r) == r]
            if not placed:
                continue
            rail = short(net) in RAILS or len(self.nets[net]) > 8
            if rail:    # decoupling: the biggest part of the same group, else of the same sheet, least-loaded pad
                rank = lambda rp: (self.info[rp[0]][:2] != (sheet, group), self.info[rp[0]][0] != sheet,
                                   -self.npads[rp[0]], self.used[rp], rp)
                cand = [rp for rp in placed if self.npads[rp[0]] >= 5]
                if not cand:
                    continue
            else:       # signal: the biggest part on the net
                rank = lambda rp: (-self.npads[rp[0]], rp)
                cand = placed
            target = min(cand, key=rank)
            score = (rail, len(self.nets[net]), -self.npads[target[0]])
            if best is None or score < best[0]:
                best = (score, pin, target)
        if best is None:
            return None
        return best[1], best[2]

    def place(self, ref, pin, target):
        """Next to the pad target = (ref, pin), or at the free spot nearest to the point target = (x, y)."""
        point = not isinstance(target[0], str)
        ax, ay = target if point else self.pad_xy(*target)
        if not point:
            self.used[target] += 1
        r = 0.0 if point else 3.0 if ref.startswith("TP") else 0.6    # test pads stay out of the fan-out area
        while r < 70:
            best = None
            for k in range(max(8, int(2 * math.pi * r / 0.35))):
                a = 2 * math.pi * k / max(8, int(2 * math.pi * r / 0.35))
                x, y = round((ax + r * math.cos(a)) * 20) / 20, round((ay + r * math.sin(a)) * 20) / 20
                for rot in (0, 90, 180, 270):
                    if not self.free(ref, x, y, rot):
                        continue
                    px, py = self.geo[ref][rot][1][pin][0]
                    d = math.hypot(x + px - ax, y + py - ay)
                    if best is None or d < best[0]:
                        best = (d, x, y, rot)
            if best:
                return self.put(ref, *best[1:])
            r += 0.35
        raise SystemExit(f"no room for {ref}")

    def run(self):
        clash, yards = [], []       # fixed parts are held against each other's courtyards, not against the margins
        t = 0.051                   # the boxes of geometry() take in the courtyard lines' width: 0.025 mm on each part
        for ref, (x, y, rot) in FIXED.items():
            x0, y0, x1, y1 = self.geo[ref][rot][0]
            yard = (x + x0, y + y0, x + x1, y + y1)
            if ref not in BACK:
                clash += [(ref, other) for other, b in yards
                          if b[0] < yard[2] - t and b[2] > yard[0] + t and b[1] < yard[3] - t and b[3] > yard[1] + t]
                yards.append((ref, yard))
            self.put(ref, x, y, rot)
        if clash and STRICT_FIXED:
            raise SystemExit(f"fixed parts overlap an earlier one: {clash}")
        # The P4's decoupling capacitors, each at its own pad, in the order of the sheet's row for that pad (nearest
        # first): every pad's first capacitor, then every pad's second, and so on.
        rank = {r: [q for q in self.at_pad if self.at_pad[q] == p].index(r) for r, p in self.at_pad.items()}
        for ref in sorted((r for r in self.at_pad if r not in self.pos), key=lambda r: (rank[r], int(self.at_pad[r]))):
            self.place(ref, "1", ("U1", self.at_pad[ref]))
        todo = [r for r in self.comps if r not in self.pos]
        # Test pads of P4 pins go straight after the ICs, right outside the fan-out area: a short straight route
        # instead of a long one through the ring of passives. Other test pads come last.
        own = lambda r: r.startswith("TP") and any(n == "U1" for n, _ in self.nets[self.netof[(r, "1")]])
        order = lambda r: (r.startswith("TP") and not own(r), self.npads[r] < 3 and not own(r), -self.npads[r], r)
        while todo:
            ready = [(r, self.anchor(r)) for r in sorted(todo, key=order)]
            ready = [(r, a) for r, a in ready if a]
            if not ready:
                if any(r not in LAST for r in todo):
                    raise SystemExit(f"no placed neighbour for {todo}")
                for ref in todo:
                    self.place(ref, "1", LAST[ref])
                break
            first = order(ready[0][0])[:2]      # one class of parts per pass: ICs, then passives, then test pads
            for ref in [r for r, _ in ready if order(r)[:2] == first]:
                self.place(ref, *self.anchor(ref))  # picked again: the pads' load changes within the pass
                todo.remove(ref)
        return self.pos


def plan_fanout(board, crit, nets=("GND", "3V3")):
    """[(net, pad x, pad y, via x, via y, side)]: a via next to every pad of the plane nets, so the router only has
    to route signals. Fine-pitch pads (under 0.35 mm) are left to the router; pads of 1.25 mm and more on parts
    with more than 8 pads (exposed pads, module ground pads) get the via in their centre."""
    pads = [(fp, p) for fp in board.GetFootprints() for p in fp.Pads()]
    rect = lambda p: (MM(p.GetBoundingBox().GetLeft()), MM(p.GetBoundingBox().GetTop()),
                      MM(p.GetBoundingBox().GetRight()), MM(p.GetBoundingBox().GetBottom()))
    rects = np.array([rect(p) for _, p in pads])
    u1 = next(fp for fp in board.GetFootprints() if fp.GetReference() == "U1").GetPosition()
    halo = (MM(u1.x) - 8.6, MM(u1.y) - 8.6, MM(u1.x) + 8.6, MM(u1.y) + 8.6)     # the P4's fan-out area stays free
    blocked = [halo, *[box for layer, net, box in critical.ZONES if layer == critical.SUPPLY]]
    plan, fine = [], []

    def gap(x, y, skip):        # distance from a point to the nearest pad rectangle other than `skip`
        dx = np.maximum(np.maximum(rects[:, 0] - x, x - rects[:, 2]), 0)
        dy = np.maximum(np.maximum(rects[:, 1] - y, y - rects[:, 3]), 0)
        d = np.hypot(dx, dy)
        if skip < len(d):
            d[skip] = 9
        return d.min()

    def ok(x, y, i):
        if not (0.7 < x < W - 0.7 and 0.7 < y < H - 0.7) or any(math.hypot(x - hx, y - hy) < 2.7 for hx, hy in mech.HOLES):
            return False
        if any(b[0] < x < b[2] and b[1] < y < b[3] for b in blocked):
            return False
        if any(b[0] - 0.25 < x < b[2] + 0.25 and b[1] - 0.25 < y < b[3] + 0.25 for b in critical.NO_B + critical.NO_IN + critical.NO_VIA):
            return False        # a via is copper on B.Cu too
        return gap(x, y, i) >= 0.36 and all(math.hypot(x - q[3], y - q[4]) >= 0.6 for q in plan) and not crit.near(x, y, 0.2)

    def clear(net, a, b, layer="F.Cu"):
        """A new stub a-b keeps 0.3 mm from the stubs and 0.4 mm from the vias of other nets, and 0.1 mm (edge to
        edge) from the critical tracks of other nets on its layer."""
        if any(n != net and lay == layer and route.seg_seg(a, b, c, d) < 0.2 + wd / 2 for n, lay, wd, c, d in crit_segs):
            return False
        return all(q[0] == net or (route.seg_seg(a, b, (q[1], q[2]), (q[3], q[4])) >= 0.3 and route.seg_dist((q[3], q[4]), a, b) >= 0.4)
                   for q in plan)

    crit_segs = list(crit.segments())

    def served(net, layer, box):
        """A critical track of the pad's own net ends in the pad, or a critical via of that net stands in it: its
        group has seen to it."""
        return any(n == net and lay == layer and any(box[0] <= q[0] <= box[2] and box[1] <= q[1] <= box[3] for q in (c, d))
                   for n, lay, wd, c, d in crit_segs) \
            or any(n == net and box[0] <= x <= box[2] and box[1] <= y <= box[3] for n, x, y, *_ in crit.vias)

    for i, (fp, pad) in enumerate(pads):
        if pad.GetNetname() not in nets or pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            continue
        side = "F" if pad.IsOnLayer(pcbnew.F_Cu) else "B"     # the stub is on the pad's own side
        x0, y0, x1, y1 = rects[i]
        if served(pad.GetNetname(), side + ".Cu", rects[i]):
            continue
        cx, cy, w, h = round(float(x0 + x1) / 2, 3), round(float(y0 + y1) / 2, 3), float(x1 - x0), float(y1 - y0)
        if min(w, h) < 0.35:
            fine.append((fp, pad.GetNetname(), cx, cy, w, h))
            continue
        if min(w, h) >= 1.25 and fp.GetPadCount() > 8 and side == "F" \
                and not any(b[0] - 0.25 < cx < b[2] + 0.25 and b[1] - 0.25 < cy < b[3] + 0.25 for b in critical.NO_B + critical.NO_IN + critical.NO_VIA):
            plan.append((pad.GetNetname(), cx, cy, cx, cy, side))
            continue
        ox, oy = cx - MM(fp.GetPosition().x), cy - MM(fp.GetPosition().y)
        base = math.atan2(oy, ox) if abs(ox) + abs(oy) > 0.05 else 0.0
        for extra, turn in ((e, s) for e in (0.0, 0.25, 0.5, 0.75, 1.0, 1.5) for s in (0, 90, -90, 180, 45, -45, 135, -135)):
            a = base + math.radians(turn)
            reach = min(w / 2 / abs(math.cos(a)) if abs(math.cos(a)) > 1e-6 else 99,
                        h / 2 / abs(math.sin(a)) if abs(math.sin(a)) > 1e-6 else 99)
            d = reach + 0.43 + extra
            x, y = round(cx + d * math.cos(a), 3), round(cy + d * math.sin(a), 3)
            if ok(x, y, i) and clear(pad.GetNetname(), (cx, cy), (x, y), side + ".Cu") \
                    and all(gap(cx + s * math.cos(a), cy + s * math.sin(a), i) >= 0.24 for s in np.arange(reach, d, 0.1)):
                plan.append((pad.GetNetname(), cx, cy, x, y, side))
                break
    # Fine-pitch pads (P4 supply pins, FFC and USB-C pins): the router does not connect these to a plane on its
    # own. One via per run of neighbouring pads of the same net, straight out from the pad row; two vias that
    # would trap the pin between them are pushed 0.1 mm apart.
    runs = []
    for fp, net, cx, cy, w, h in fine:
        fx, fy = MM(fp.GetPosition().x), MM(fp.GetPosition().y)
        n = (0.0, math.copysign(1, cy - fy)) if w < h else (math.copysign(1, cx - fx), 0.0)
        last = runs[-1] if runs else None
        if last and last["fp"] is fp and last["net"] == net and last["n"] == n and math.hypot(cx - last["pads"][-1][0], cy - last["pads"][-1][1]) < 0.55:
            last["pads"].append((cx, cy))
        else:
            runs.append(dict(fp=fp, net=net, n=n, pads=[(cx, cy)], reach=max(w, h) / 2 + 0.6))
    spots = []
    for r in runs:
        mx, my = sum(q[0] for q in r["pads"]) / len(r["pads"]), sum(q[1] for q in r["pads"]) / len(r["pads"])
        spots.append([mx + r["n"][0] * r["reach"], my + r["n"][1] * r["reach"]])
    for i, a in enumerate(spots):
        for j in range(i + 1, len(spots)):
            b, n = spots[j], runs[i]["n"]
            if runs[i]["fp"] is runs[j]["fp"] and runs[j]["n"] == n and 0.6 <= math.hypot(a[0] - b[0], a[1] - b[1]) < 0.95:
                s = 0.1 if (b[0] - a[0]) * n[1] + (b[1] - a[1]) * n[0] > 0 else -0.1     # along the pad row
                a[0], a[1], b[0], b[1] = a[0] - s * abs(n[1]), a[1] - s * abs(n[0]), b[0] + s * abs(n[1]), b[1] + s * abs(n[0])
    for r, (sx, sy) in zip(runs, spots):
        n = r["n"]
        for out, side in ((o, s) for o in (0.0, 0.35, 0.7, 1.05) for s in (0.0, 0.15, -0.15, 0.3, -0.3)):
            x, y = round(sx + n[0] * out + abs(n[1]) * side, 3), round(sy + n[1] * out + abs(n[0]) * side, 3)
            if 0.7 < x < W - 0.7 and 0.7 < y < H - 0.7 and gap(x, y, len(rects)) >= 0.33 and not crit.near(x, y, 0.2) \
                    and not any(b[0] - 0.25 < x < b[2] + 0.25 and b[1] - 0.25 < y < b[3] + 0.25 for b in critical.NO_B + critical.NO_IN + critical.NO_VIA) \
                    and all(math.hypot(x - q[3], y - q[4]) >= 0.6 for q in plan) and all(clear(r["net"], q, (x, y)) for q in r["pads"]):
                plan.extend((r["net"], px, py, x, y, "F") for px, py in r["pads"])
                break
    return plan


def apply_fanout(board, plan):
    """Adds the vias and stubs of `plan` that are not on the board yet (the session import can drop them)."""
    have = {(v.GetPosition().x, v.GetPosition().y) for v in board.GetTracks() if v.GetClass() == "PCB_VIA"}
    stubs = {(t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y) for t in board.GetTracks() if t.GetClass() != "PCB_VIA"}
    for net, cx, cy, vx, vy, side in plan:
        a, b = P(cx, cy), P(vx, vy)
        if (b.x, b.y) not in have:
            have.add((b.x, b.y))
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(b)
            via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            via.SetWidth(IU(0.4))
            via.SetDrill(IU(0.2))
            via.SetNet(board.FindNet(net))
            via.SetLocked(True)
            board.Add(via)
        if (cx, cy) != (vx, vy) and (a.x, a.y, b.x, b.y) not in stubs and (b.x, b.y, a.x, a.y) not in stubs:
            track = pcbnew.PCB_TRACK(board)
            track.SetStart(a)
            track.SetEnd(b)
            track.SetWidth(IU(0.2))
            track.SetLayer(pcbnew.F_Cu if side == "F" else pcbnew.B_Cu)
            track.SetNet(board.FindNet(net))
            track.SetLocked(True)
            board.Add(track)


def bridge_usb(board):
    """Joins J1's two D+ pads (A6, B6) below the pad row and its two D- pads (B7, A7) above it, as locked tracks.
    The four pads alternate in one row, so one pair has to go round each side. Left to the router, a VBUS track
    under the row can shut A6 in."""
    j1 = board.FindFootprintByReference("J1")
    pad = {p.GetNumber(): p for p in j1.Pads()}
    have = {(t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y) for t in board.GetTracks() if t.GetClass() != "PCB_VIA"}
    for a, b, side in (("A6", "B6", 1), ("B7", "A7", -1)):      # side: +1 on the connector's side of the row, -1 inside
        (ax, y), bx = (MM(pad[a].GetPosition().x), MM(pad[a].GetPosition().y)), MM(pad[b].GetPosition().x)
        half = MM(max(pad[a].GetSize().x, pad[a].GetSize().y)) / 2
        y1, y2 = y + side * (half + 0.08), y + side * (half + 0.26)        # 0.21 mm from the pad between them
        pts = [(ax, y), (ax, y1), (ax + 0.18, y2), (bx - 0.18, y2), (bx, y1), (bx, y)]
        for s, e in zip(pts, pts[1:]):
            s, e = P(*s), P(*e)
            if (s.x, s.y, e.x, e.y) in have:
                continue
            track = pcbnew.PCB_TRACK(board)
            track.SetStart(s), track.SetEnd(e), track.SetWidth(IU(0.1)), track.SetLayer(pcbnew.F_Cu)
            track.SetNet(pad[a].GetNet()), track.SetLocked(True)
            board.Add(track)


def populate(board, fps, comps, nets, pos, info, back=()):
    """Puts the footprints on the board with the symbol's fields, path and nets, so schematic parity holds."""
    netof = {(ref, pin): net for net, nodes in nets.items() for ref, pin in nodes}
    for ref, c in comps.items():
        fp, (x, y, rot) = fps[ref], pos[ref]
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetPath(pcbnew.KIID_PATH(c["path"]))
        fp.SetSheetname(f"/{c['sheet']}/")
        fp.SetSheetfile(c["sheetfile"])
        fp.SetDNP(c["dnp"])
        fp.SetExcludedFromBOM(False)            # as in the schematic, whatever the library footprint says
        for name, text in c["fields"].items():  # the parity check compares every symbol field
            if name != "Footprint":
                fp.SetField(name, text)
                fp.GetField(name).SetVisible(False)
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        fp.Reference().SetLayer(pcbnew.F_Fab)   # designators go on the assembly drawing, not on silkscreen
        fp.Reference().SetPosition(P(x, y))
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(IU(0.4), IU(0.4)))
        fp.Reference().SetTextThickness(IU(0.06))
        fp.Value().SetVisible(False)
        board.Add(fp)
        if ref in back:         # after Add: flipping a footprint that is not on a board crashes pcbnew
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        for pad in fp.Pads():
            net = netof.get((ref, pad.GetNumber()))
            if net:
                pad.SetNet(board.FindNet(net))


def holes(board, positions):
    for i, (x, y) in enumerate(positions, 1):
        fp = load_footprint("MountingHole:MountingHole_2.2mm_M2")
        fp.SetReference(f"H{i}")
        fp.SetBoardOnly(True)
        fp.SetPosition(P(x, y))
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        board.Add(fp)


def logo(board):
    fp = load_footprint(LOGO[0])
    fp.SetReference("LOGO1")
    fp.SetBoardOnly(True)
    fp.SetPosition(P(*LOGO[1:]))
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    board.Add(fp)
    fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)     # after Add, as in populate()


def cmd_place():
    comps, nets = read_netlist()
    info = sheet_groups()
    PCB.unlink(missing_ok=True)
    board = pcbnew.NewBoard(str(PCB))
    board.SetCopperLayerCount(6)
    for name in (*critical.GND_PLANES, critical.SUPPLY):     # as a signal layer the router shreds a plane
        board.SetLayerType(board.GetLayerID(name), pcbnew.LT_POWER)
    rules(board)
    outline(board)
    for name in nets:
        board.Add(pcbnew.NETINFO_ITEM(board, name))
    fps, geo = {}, {}
    for ref, c in comps.items():
        fp = fps[ref] = load_footprint(c["fp"])
        geo[ref] = geometry(fp)
    if FIXED["J1"][1] is None:      # USB-C: put the footprint's "PCB Edge" line on the bottom edge
        fps["J1"].SetOrientationDegrees(0)      # geometry() leaves the footprint rotated
        edge = [g.GetBoundingBox().Centre().y for g in fps["J1"].GraphicalItems()
                if g.GetLayer() == pcbnew.Dwgs_User and g.GetClass() == "PCB_SHAPE"]
        assert len(edge) == 1, "USB-C footprint: expected one PCB Edge line"
        FIXED["J1"] = (FIXED["J1"][0], round(H - MM(edge[0]), 3), 0)
    FIXED.update({ref: (x, y, rot % 360) for ref, (x, y, rot) in critical.PLACE.items()})    # the groups write -90 for 270
    # The critical nets are drawn from the fixed parts' pads before anything else is placed: no part may stand on
    # them. J1 is taken where it will stand, on the tab (see below).
    spot = {**FIXED, "J1": (FIXED["J1"][0], round(FIXED["J1"][1] + mech.USB_TAB[1], 3), 0)}

    def pad(ref, num):
        x, y, rot = spot[ref]
        px, py = geo[ref][rot][1][str(num)][0]
        return (x - px, y + py) if ref in BACK else (x + px, y + py)    # a part on the back is mirrored left to right
    crit = critical.build(pad)
    KEEPOUT.extend(crit.keepouts())
    KEEPOUT.extend(critical.NO_F)
    pos = Placer(comps, nets, info, geo, tight=critical.PLACE, at_pad=decoupling()).run()
    # The receptacle stands on the board's tab, mech.USB_TAB[1] further out. The placer sees it at the board's bottom
    # edge, so the parts around it keep their places and the strip between the two positions stays free for the
    # tracks to its pads.
    pos["J1"] = (pos["J1"][0], round(pos["J1"][1] + mech.USB_TAB[1], 3), pos["J1"][2])
    populate(board, fps, comps, nets, pos, info, BACK)
    real = {(fp.GetReference(), p.GetNumber()): p.GetPosition() for fp in board.GetFootprints() for p in fp.Pads()}
    off = [(ref, num) for ref in spot for num in geo[ref][0][1] if num and (ref, num) in real
           and math.dist(pad(ref, num), (MM(real[(ref, num)].x), MM(real[(ref, num)].y))) > 1e-3 and len(geo[ref][0][1][num]) == 1]
    assert not off, f"pads of fixed parts are not where the critical routes were drawn from: {off[:6]}"
    holes(board, mech.HOLES)
    logo(board)
    supply = board.GetLayerID(critical.SUPPLY)
    for name in critical.GND_PLANES:
        zone(board, "GND", board.GetLayerID(name), name="GND plane")
    zone(board, "3V3", supply, name="3V3 plane")
    # Inside the P4's pad rows there are only ground vias, so the area under the chip cuts no 3V3 via off; its fingers
    # reach the VDD_HP capacitors' vias (tools/crit/p4.py).
    zone(board, "VDD_HP", supply, polys=critical.MODULES["p4"].VDD_HP, priority=1, name="VDD_HP under U1").SetIslandRemovalMode(
        pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    critical_areas(board)
    plan = plan_fanout(board, crit)
    apply_fanout(board, plan)
    bridge_usb(board)
    print(f"critical nets: {crit.apply(board)} locked tracks and vias")
    (OUT / "fanout.json").write_text(json.dumps(plan))
    crit.dump(OUT / "critical.json")
    print(f"plane fan-out: {len(plan)} vias")
    pcbnew.SaveBoard(str(PCB), board)
    pcbnew.GetSettingsManager().SaveProject()
    text = PCB.read_text()
    assert text.count("\t(setup\n") == 1 and "(stackup" not in text
    PCB.write_text(text.replace("\t(setup\n", "\t(setup\n" + STACKUP, 1))
    shutil.copy(PCB, OUT / "placed.kicad_pcb")
    dsn = OUT / f"{sch.PROJECT}.dsn"
    pcbnew.ExportSpecctraDSN(board, str(dsn))
    # The router gets 0.093 mm clearance: a little margin over KiCad's 0.09 mm for rounding at arcs and vias.
    tune_dsn(dsn, pos["U1"])
    auto = len(comps) - len(FIXED)
    print(f"placed {len(comps)} parts ({len(FIXED)} fixed, {auto} automatic), {len(nets)} nets -> {PCB.relative_to(sch.ROOT)}")


def outer_only(text):
    """The inner signal layer carries the scripted lines only: the router's net classes are split in two.

    Left to itself the router draws supply tracks on the inner signal layer (VBUS, 0.2 mm in 0.5 oz copper:
    74 A/mm2 by check_power). A net without locked copper there goes into a twin class "NAME_outer" with
    "use_layer F.Cu B.Cu" in its circuit scope. A net with locked copper there stays as it is: with "use_layer"
    the router does not count that copper as a connection and draws the net a second time on the outer layers
    (both Ethernet transmit lines). check_layout G6 and G7 hold the result against this.
    """
    net, wiring = text.index("(network"), text.index("(wiring")
    inner = set(re.findall(r'\(wire\s*\(path %s [^)]*\)\s*\(net ("[^"]*"|[^\s)]+)\)' % re.escape(critical.INNER), text[wiring:]))
    assert inner, "no locked copper on the inner signal layer"
    done = []

    def split(m):
        name, nets, body = m.group(1), re.findall(r'"[^"]*"|\S+', m.group(2)), m.group(3)
        assert body.count("      (circuit\n") == 1, name
        stay, out = [n for n in nets if n in inner], [n for n in nets if n not in inner]
        done.append((name, len(stay), len(out)))
        both = [(name, stay, body), (name + "_outer" if stay else name, out, body.replace("      (circuit\n", "      (circuit\n        (use_layer F.Cu B.Cu)\n"))]
        return "".join(f"\n    (class {n} {' '.join(ns)}{b}" for n, ns, b in both if ns)

    head, n = re.subn(r'\n    \(class (\S+)(.*?)(\n      \(circuit\n.*?\n    \))', split, text[net:wiring], flags=re.S)
    assert n == text.count("\n    (class ", net, wiring) and sum(k for _, k, _ in done) == len(inner), (done, sorted(inner))
    print("router: outer layers only for", sum(k for *_, k in done), "nets; all layers for the", len(inner), f"with locked copper on {critical.INNER}")
    return text[:net] + head + text[wiring:]


def tune_dsn(dsn, u1, keepout=True, outer=True):
    """Router-only changes to the exported DSN: clearance margin, no new vias under the P4, and nothing of the
    router's on the inner signal layer.

    The router gets 0.093 mm clearance, a little over KiCad's 0.09 mm, for rounding at arcs and vias. Without the
    via keep-out it drops signal vias between the P4's pad rows and its exposed pad, which cuts the VDD_HP area
    on the supply plane into pieces. The keep-out is not in the KiCad board: the fan-out vias there are intended.
    keepout=False drops it for a last pass: a pad whose way out is blocked may then leave inwards. Check the
    DRC report for VDD_HP afterwards. outer=False leaves every signal layer open to every net (for
    a trial board without locked copper, where outer_only would find none).
    """
    text = dsn.read_text()
    assert "(clearance 90)" in text or "(clearance 90.1)" in text
    text = text.replace("(clearance 90)", "(clearance 93)").replace("(clearance 90.1)", "(clearance 93)")
    # critical.NO_F: no new track on F.Cu there (round the crystal); the locked tracks inside stay
    keep = "".join(f'    (keepout "" (rect F.Cu {a * 1000:g} {-d * 1000:g} {c * 1000:g} {-b * 1000:g}))\n' for a, b, c, d in critical.NO_F)
    no_via = list(critical.NO_VIA)      # the VDD_HP fingers on the supply plane, which the router does not see
    if keepout:
        no_via.append((u1[0] - 4.45, u1[1] - 4.45, u1[0] + 4.45, u1[1] + 4.45))
    keep += "".join(f'    (via_keepout "" (rect {layer} {a * 1000:g} {-d * 1000:g} {c * 1000:g} {-b * 1000:g}))\n'
                    for a, b, c, d in no_via for layer in ("F.Cu", "B.Cu"))
    if outer:
        text = outer_only(text)
    marker = "    (via "       # the first one is the via list of the structure section
    assert marker in text and text.index(marker) < text.index("(placement")
    dsn.write_text(text.replace(marker, keep + marker, 1))


def freerouting(dsn, ses, passes):
    log = OUT / "freerouting.log"
    with log.open("a") as f:
        subprocess.run([str(JAVA), "-jar", str(JAR), "-de", str(dsn), "-do", str(ses), "-mp", passes,
                        "--gui.enabled=false", "--api_server.enabled=false", "--router.automatic_neckdown=false",
                        "--router.scoring.via_costs=25",
                        "--usage_and_diagnostic_data.disable_analytics=true"], stdout=f, stderr=subprocess.STDOUT, check=False)
    if not ses.exists():
        raise SystemExit(f"Freerouting wrote no session file, see {log}")


def cmd_finish(passes="15", free=""):
    """Second router session on the routed board: the first one stops with a few connections it keeps ripping up."""
    dsn, ses = OUT / f"{sch.PROJECT}.dsn", OUT / f"{sch.PROJECT}.ses"
    shutil.copy(OUT / "placed.kicad_pcb", PCB)
    board = pcbnew.LoadBoard(str(PCB))
    if not pcbnew.ImportSpecctraSES(board, str(ses)):
        raise SystemExit("session import failed")
    apply_fanout(board, json.loads((OUT / "fanout.json").read_text()))
    bridge_usb(board)
    route.Plan.load(OUT / "critical.json").apply(board)
    pcbnew.ExportSpecctraDSN(board, str(dsn))
    u1 = board.FindFootprintByReference("U1").GetPosition()
    tune_dsn(dsn, (MM(u1.x), MM(u1.y)), keepout=not free)
    ses.unlink()
    freerouting(dsn, ses, passes)
    cmd_import()


def cmd_route(passes="40"):
    dsn, ses = OUT / f"{sch.PROJECT}.dsn", OUT / f"{sch.PROJECT}.ses"
    ses.unlink(missing_ok=True)
    (OUT / "freerouting.log").unlink(missing_ok=True)
    freerouting(dsn, ses, passes)
    cmd_import()


def cmd_import():
    """Session file -> board: tracks and vias, plane fan-out, outer GND pours, zone fill."""
    shutil.copy(OUT / "placed.kicad_pcb", PCB)     # start again from the unrouted board the DSN was made from
    board = pcbnew.LoadBoard(str(PCB))
    if not pcbnew.ImportSpecctraSES(board, str(OUT / f"{sch.PROJECT}.ses")):
        raise SystemExit("session import failed")
    apply_fanout(board, json.loads((OUT / "fanout.json").read_text()))
    bridge_usb(board)
    route.Plan.load(OUT / "critical.json").apply(board)
    for ref in ("J1", "P1"):    # USB-C GND pins, contact part's GND pins: two thermal spokes do not fit
        for pad in board.FindFootprintByReference(ref).Pads():
            pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    for ref, num in critical.VIA_IN_PAD:    # a pad with its own via: solid to the pour, where the pour reaches it
        for pad in board.FindFootprintByReference(ref).Pads():      # every pad of that number (an exposed pad's vias)
            if pad.GetNumber() == num:
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    tracks = board.GetTracks()
    vias = sum(t.GetClass() == "PCB_VIA" for t in tracks)
    narrow = [t for t in tracks if t.GetClass() != "PCB_VIA" and t.GetWidth() < IU(0.1)]
    for t in narrow:    # the router necks down below the 0.1 mm minimum at some pads
        t.SetWidth(IU(0.1))
    # The router leaves a few segments of a micron or two, which KiCad reports as dangling. Removed after the last
    # GetTracks(): pcbnew's Python track list is unusable once an item has been removed.
    stubs = [t for t in tracks if t.GetClass() != "PCB_VIA" and t.GetLength() < IU(0.005)]
    for t in stubs:
        board.Remove(t)
    for layer in (pcbnew.F_Cu, board.GetLayerID(critical.INNER), pcbnew.B_Cu):   # the inner signal layer too: its
        zone(board, "GND", layer, name="GND pour")                                # copper balances the planes' (warp)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(PCB), board)
    print(f"imported {len(tracks) - vias - len(stubs)} track segments, {vias} vias, widened {len(narrow)} segments "
          f"to 0.1 mm, removed {len(stubs)} stubs under 5 um")


def cmd_fab():
    """Fabrication and review outputs in out/fab. Draft data: do not order boards from it."""
    fab = sch.ROOT / "out" / "fab"
    (fab / "gerber").mkdir(parents=True, exist_ok=True)
    cli = lambda *a: subprocess.run(["kicad-cli", "pcb", *a, str(PCB)], check=True, stdout=subprocess.DEVNULL)
    cli("export", "gerbers", "-o", str(fab / "gerber"), "--subtract-soldermask", "-l",
        "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Fab,Edge.Cuts")
    cli("export", "drill", "-o", str(fab / "gerber") + "/", "--excellon-separate-th", "--generate-map", "--map-format", "pdf")
    cli("export", "pos", "-o", str(fab / "maratus-core-pos.csv"), "--format", "csv", "--units", "mm", "--side", "front",
        "--exclude-dnp")
    # Espressif's footprints point at ${KICAD9_3RD_PARTY}/3dmodels/com_github_espressif_kicad-libraries/...; give
    # kicad-cli that path through a link to the submodule.
    third = sch.ROOT / "out" / "3rdparty"
    (third / "3dmodels").mkdir(parents=True, exist_ok=True)
    link = third / "3dmodels" / "com_github_espressif_kicad-libraries"
    if not link.exists():
        link.symlink_to(sch.ROOT / "hardware" / "lib" / "espressif" / "3dmodels")
    models = ("-D", f"KICAD9_3RD_PARTY={third}", "--subst-models", "--no-dnp")
    cli("export", "step", "-f", "-o", str(sch.ROOT / "mechanical" / "core" / "maratus-core-pcb.step"), *models)
    cli("export", "glb", "-f", "-o", str(OUT / "board.glb"), *models, "--include-tracks", "--include-pads",
        "--include-silkscreen")
    # Parts whose 3D model is missing, as boxes for tools/enclosure.py: ref -> x, y, rotation, w, h, height.
    board = pcbnew.LoadBoard(str(PCB))
    boxes = {}
    for ref, (w, h, z) in NO_MODEL.items():
        fp = board.FindFootprintByReference(ref)
        boxes[ref] = (MM(fp.GetPosition().x), MM(fp.GetPosition().y), fp.GetOrientationDegrees(), w, h, z)
    (OUT / "placeholders.json").write_text(json.dumps(boxes))
    for side in ("top", "bottom"):
        cli("render", "-o", str(fab / f"maratus-core-{side}.png"), "--side", side, "-w", "1500", "-h", "1900",
            "--background", "opaque", "--quality", "basic", *models[:2])
    print(f"outputs in {fab.relative_to(sch.ROOT)} and mechanical/core/maratus-core-pcb.step")


if __name__ == "__main__":
    cmd = {"place": cmd_place, "route": cmd_route, "finish": cmd_finish, "import": cmd_import, "fab": cmd_fab}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    if not cmd:
        sys.exit(__doc__)
    cmd(*sys.argv[2:])
