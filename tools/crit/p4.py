"""Group p4: the P4 (U1) with its ring, and the other parts of the p4-core sheet.

The ring is tools/ring.py: U1's 39 supply capacitors, the 40 MHz crystal Y1 with its series resistors and load
capacitors, the core converter U4 with L201 and its divider, the reference, pull-up and USB-C series resistors, placed
and drawn once in the chip's own frame. This module puts it on the board with the chip at
U1 and gives its copper as the group's plan. Where the ring's copper ends, the other groups go on: SDIO, the C5's
lines and RMII in the north, RMII and test pads in the east, slow lines in the west, the flash, DSI and both USB pairs
in the south (ring.LANES; the neighbour rules are ring.NEIGHBOURS).

On In4.Cu the VDD_HP area under the chip has five fingers to the VDD_HP capacitors' vias (VDD_HP, drawn by
tools/pcb.py); the autorouter may put no via through a finger (NO_VIA).

The sheet's other parts: the flash U3 with its series resistors is the group flash; the test pads east of the chip
(TP208 to TP210, TP216 to TP219) are placed by the group eth, which draws their lines; the other test pads of the sheet
stand here.
"""
import math

import ring
import route
import sch

U1 = (42.5, 21.5, 0)        # room for the ring's east side before the PHY
PLACE = {"U1": U1, **ring.ring(U1[:2], U1[2])}
PLACE.update({
    "TP201": (57.5, 11, 0), "TP204": (55.05, 33.3, 0),
    "TP205": (57.1, 30.7, 0), "TP206": (27.45, 14.55, 0),
    "TP212": (14.4, 25.9, 0), "TP213": (21, 25.9, 0), "TP214": (18.8, 25.9, 0), "TP215": (16.6, 25.9, 0),
    "TP220": (44, 2, 0),
})
ZONES = []
VIA_IN_PAD = ring.via_pads()


def at(x, y):
    """A point of the chip's frame on the board."""
    return ring.to_board(U1[:2], U1[2], x, y)


def box(x0, y0, x1, y1):
    (ax, ay), (bx, by) = at(x0, y0), at(x1, y1)
    return (round(min(ax, bx), 3), round(min(ay, by), 3), round(max(ax, bx), 3), round(max(ay, by), 3))


# Round the crystal (chip frame: Y1, its load capacitors and the two lines up from R204 and R205) no foreign part and
# no foreign track on F.Cu, and no track under Y1's courtyard on the inner signal layer and on B.Cu (the crystal rules
# of docs/layout-brief.md; tools/check_layout.py X3, X6). Vias are not ruled out under Y1: the ground vias in its
# pads 2 and 4 stand there.
NO_F = [box(-6.2, -15.0, 0.4, -7.5)]
NO_TRACK = [(layer, box(-4.295, -12.945, -0.105, -9.455)) for layer in ("In2.Cu", "B.Cu")]


def vdd_hp():
    """In4.Cu, VDD_HP: the area under the chip and the fingers of ring.FINGERS, as polygons (board points) whose
    union is the zone. A finger is a rectangle per segment and an octagon at each corner."""
    a = ring.VDD_HP_AREA
    polys = [[at(x, y) for x, y in ((-a, -a), (a, -a), (a, a), (-a, a))]]
    for _, w, pts in ring.FINGERS:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            d = math.hypot(x1 - x0, y1 - y0)
            nx, ny = -(y1 - y0) / d * w / 2, (x1 - x0) / d * w / 2
            polys.append([at(*p) for p in ((x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny))])
        r = w / 2 / math.cos(math.pi / 8)
        polys += [[at(x + r * math.cos(math.pi / 8 + k * math.pi / 4), y + r * math.sin(math.pi / 8 + k * math.pi / 4))
                   for k in range(8)] for x, y in pts]
    return polys


VDD_HP = vdd_hp()
# The fingers, 0.3 mm wider on each side: a via of another net there would cut one (the autorouter does not see the
# zones of a plane layer).
NO_VIA = [box(min(x0, x1) - w / 2 - 0.3, min(y0, y1) - w / 2 - 0.3, max(x0, x1) + w / 2 + 0.3, max(y0, y1) + w / 2 + 0.3)
          for _, w, pts in ring.FINGERS for (x0, y0), (x1, y1) in zip(pts, pts[1:])]


def pad_nets():
    """(ref, pad number) -> net, from the netlist that `tools/pcb.py place` exports first (out/pcb/core.net): the
    ring's tables name pins and pads, not nets."""
    tree = sch.parse((sch.ROOT / "out" / "pcb" / "core.net").read_text())
    one = lambda node, key: sch.uq(sch.kids(node, key)[0][1])   # noqa: E731
    return {(one(node, "ref"), one(node, "pin")): one(net, "name")
            for net in sch.kids(sch.kids(tree, "nets")[0], "net") for node in sch.kids(net, "node")}


def build(pad):
    nets = pad_nets()
    tracks, vias = ring.copper(U1[:2], U1[2], lambda ref, n: nets[(ref, str(n))])
    plan = route.Plan()
    for net, layer, width, pts in tracks:
        plan.track(net, layer, width, pts)
    for net, x, y, dia, drill, _ in vias:
        plan.via(net, x, y, dia, drill)
    return plan
