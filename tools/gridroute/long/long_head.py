"""Group long: the slow lines that cross the board, from the P4's ring to the parts at the far ends.

Slow signals and DC lines: no impedance and no length rule; 0.1 mm tracks, 0.2 mm for supplies, 0.4 / 0.2 mm vias.
The four ADC lines start in pad 1 of the ring's 100 nF (C240 to C243, tools/ring.py), beside the capacitors' own ground
pads: where a line cannot leave on F.Cu, a via in the pad takes it to B.Cu (ADC, VIA_IN_PAD). The router runs on a
board that has all four vias (tools/gridroute/long/long0.py) and the table keeps the ones a route uses.

The routes were found by a grid router (tools/gridroute/long/lmaze.py: negotiated congestion) on the placed board of
all other groups, and are stored here as a fixed table (ROUTED): nothing is computed when the placer runs. Rules the
router kept: 0.1 mm to foreign copper, 0.5 mm to the board edge, 3 mm round the screw holes, no track or via in
critical.NO_B / NO_F / NO_TRACK, no via under the P4, in the plane areas of other nets or in critical.NO_VIA, vias
0.3 mm (edge) from the fast tracks of every layer, F.Cu and B.Cu only; closer than 0.3 mm beside a fast track on the
same layer costs more, and a fast track on the other outer layer is crossed at a right angle only.
ENDS holds the pads the routes end in with the centres they were drawn to: build() stops if one of them has moved.
"""
import math

import route

PLACE = {
@PLACE@
}
ZONES = []
SV = (0.4, 0.2)     # via of these lines
ADC = {@ADC@}     # the capacitors whose pad 1 has a via to B.Cu
VIA_IN_PAD = [(c, "1") for c in ADC]
# Drawn by hand (2026-12-20), where the grid router finds no way:
# - TP_GPIO53 from the ring's north exit to TP220: B.Cu straight north at x 43.1, 0.2 mm beside ETH_MDIO as at the exits
#   (the router keeps more than that), and a via inside TP220's pad (tools/crit/eth.py VIA_IN_PAD).
# - VDD_PSRAM to TP203: the rail's copper lies west of the ring's capacitor column, and the exits on B.Cu close the back.
#   So the line leaves the south end of the rail's In2.Cu link, runs east at y 26.02 between the capacitors' ground vias
#   (0.46 mm from each centre) and comes up through a via west of the Ethernet pairs' lane (no via from x 59.24 on).
HAND = [("/p4-core/TP_GPIO53", "B.Cu", 0.1, [(43.1, 11.9), (43.1, 2.6), (43.7, 2.0)]),
        ("VDD_PSRAM", "In2.Cu", 0.2, [(47.45, 25.14), (48.33, 26.02), (58.7, 26.02), (58.7, 29.1)]),
        ("VDD_PSRAM", "F.Cu", 0.2, [(58.7, 29.1), (59.6, 29.1)])]
HAND_VIAS = [("/p4-core/TP_GPIO53", 43.7, 2.0), ("VDD_PSRAM", 58.7, 29.1)]
HAND_PADS = {("TP220", 1): (44.0, 2.0), ("TP203", 1): (59.6, 29.1)}


def build(pad):
    off = [k for k, xy in ENDS.items() if math.dist(pad(*k), xy) > 1e-3]
    assert not off, f"long: pads moved under the routes: {off[:6]}"
    p = route.Plan()
    moved = [k for k, xy in HAND_PADS.items() if math.dist(pad(*k), xy) > 1e-3]
    assert not moved, f"long: pads moved under the hand-drawn lines: {moved}"
    for net, layer, width, pts in HAND:
        p.track(net, layer, width, pts)
    for net, x, y in HAND_VIAS:
        p.via(net, x, y, *SV)
    for c, net in ADC.items():
        p.via(net, *pad(c, 1), *SV)
    for r in ROUTED.values():
        for net, layer, width, pts in r["tracks"]:
            p.track(net, layer, width, pts)
        for net, x, y in r["vias"]:
            p.via(net, x, y, *SV)
    return p
