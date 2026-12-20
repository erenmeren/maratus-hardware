"""Group dsi: MIPI DSI from the ring's exits south of the P4 (U1) to the panel connector J2.

J2 is an FH34SRJ-20S-0.5SH at (37.31, 50.03), rot 180, opening to the north; its contact row lies at y 49.63..50.43.
The ring hands the three lanes over at y 31.1 heading south (docs/research/exits.txt), west to east: the clock
on In2.Cu (N 41.183, P 41.492), D1 on F.Cu right above it (P 41.218, N 41.472), D0 on In2.Cu (P 42.411, N 42.719).
J2 wants them west to east as D0 (pads 3 N, 4 P), clock (6 N, 7 P), D1 (9 N, 10 P): mirrored, which one layer cannot
untangle (plan.md section 3, first item). So:
  - the clock runs on In2.Cu south-west and straight south to a via pair under J2's body north of pads 6/7 and enters
    them from the north on short F.Cu stubs (heading south P is on the east: the order fits);
  - D1 goes on F.Cu straight south over the clock's lane while the clock turns away, and down to In2.Cu at y 34.8,
    between the clock and D0 (the ring's lanes end at y 31.1; F.Cu west of x 40.6 to y 34.6 is the flash block's);
  - D1 (inner lane, x 42.35) and D0 (outer lane, x 43.3) run south on In2.Cu east of J2's LED vias, turn west south
    of the contact row (y 51.75 and 52.4) and come up through via pairs south of their pads (y 50.85) with F.Cu stubs
    north into them. The two right-hand U-turns give both pairs the P/N order the connector needs, and they make
    the north (N) line of each pair 4 x 2 x pitch x tan(22.5 deg) longer: the P lines get bumps on straight runs.
All six lines are tuned to one length from U1's pad to J2's pad, the ring's copper included (`ring_lengths`): the
P/N difference of each pair (ring + this group) is cancelled by bumps on the shorter line, and the clock and D1 get
a meander on their straight run south (D0, the outer lane round the U-turn, is the longest).
Rules (docs/layout-brief.md; Espressif's ESP32-P4 guide, PDF p.25 section 1.4.6): 100 ohm (W100/GAP on F.Cu,
W100_IN/GAP_IN on In2.Cu), within a pair 10 mil, between pairs 30 mil, a pair of ground return vias at each layer
change (a GND via within 1.0 mm of every signal via, check_layout G4), 2W to the other pairs, 3W to other fast nets.
J2's ground pads 1, 2, 5, 8, 11 have a via each beside the lanes; they are the pairs' return at the connector.
Contracts (plan.md D1, D2, D3): In2.Cu only inside x 31.5..47.6, y 31.1..53.3; south of J2 no via edge south of
y 51.95, no F.Cu south of y 52.05, no In2.Cu south of y 53.30.
"""
import collections
import math

import critical
import route
from critical import GAP, GAP_IN, GVIA, INNER, VIA, VIA_PITCH, W100, W100_IN, change
from route import bump, length, meander, offset, walk

PLACE = {}
ZONES = []
# No via of another net within 0.3 mm of this group's In2.Cu copper (plan.md D1). Measured from build()'s plan
# (each line's copper + 0.3 mm, rectangles merged where the union adds at most 0.25 mm2); build()
# checks that they still cover the lanes. tools/pcb.py tune_dsn hands them to the router as via keep-outs.
NO_VIA = [
    (32.48, 40.19, 35.63, 45.81), (33.15, 50.49, 34.73, 52.91), (33.89, 51.89, 43.07, 52.91),
    (34.59, 39.98, 35.82, 41.02), (34.59, 44.98, 35.82, 46.02), (34.65, 48.64, 35.97, 49.51),
    (34.70, 36.78, 35.82, 40.82), (34.80, 45.18, 35.82, 49.36), (34.91, 41.38, 35.82, 42.82),
    (34.91, 43.18, 35.82, 44.62), (35.07, 35.96, 36.65, 37.90), (35.89, 35.14, 37.47, 37.08),
    (36.15, 50.49, 37.63, 52.26), (36.71, 34.31, 38.29, 36.26), (36.79, 51.24, 42.47, 52.26),
    (37.54, 33.49, 39.11, 35.43), (38.36, 32.67, 39.93, 34.61), (39.18, 31.85, 40.75, 33.79),
    (39.89, 41.84, 42.67, 45.67), (40.00, 30.74, 41.85, 32.97), (40.69, 34.44, 42.36, 36.48),
    (41.43, 50.83, 43.50, 52.07), (41.55, 35.76, 42.56, 40.88), (41.63, 41.63, 42.86, 42.67),
    (41.63, 44.83, 42.86, 45.88), (41.64, 35.38, 42.86, 36.60), (41.84, 40.16, 42.56, 42.35),
    (41.84, 45.03, 42.86, 51.67), (41.95, 43.03, 42.86, 44.47), (41.98, 51.35, 43.57, 52.67),
    (42.05, 30.74, 43.57, 32.76), (42.14, 35.88, 42.86, 42.48), (42.50, 36.78, 43.50, 42.72),
    (42.79, 32.04, 43.50, 37.50), (42.79, 42.00, 43.50, 51.80), (42.85, 31.67, 43.81, 32.63),
    (42.85, 51.20, 43.81, 52.17), (43.09, 31.91, 43.81, 51.92),
]
F, I = ("F.Cu", W100, GAP), (INNER, W100_IN, GAP_IN)
S, N = (0.0, 1.0), (0.0, -1.0)
PAIRS = {"CLK": ("/DSI_CLK_P", "/DSI_CLK_N"), "D0": ("/DSI_D0_P", "/DSI_D0_N"), "D1": ("/DSI_D1_P", "/DSI_D1_N")}
# the ring's track ends (exits.txt), heading south
EXIT = {"/DSI_CLK_N": (41.183, 31.1), "/DSI_CLK_P": (41.492, 31.1), "/DSI_D1_P": (41.218, 31.1),
        "/DSI_D1_N": (41.472, 31.1), "/DSI_D0_P": (42.411, 31.1), "/DSI_D0_N": (42.719, 31.1)}

X_D1, X_D0 = 42.35, 43.30          # the lanes south, east of the LED vias (x 40.56, 41.56) and west of the lcd parts
Y_N, Y_S = 51.75, 52.40            # the lanes west, south of J2's contact row and its ground vias
Y_UP = 50.85                       # D0's and D1's via pairs south of the pads (0.195 mm from the pads' ends)
Y_CLK = 49.15                      # the clock's via pair north of its pads, under J2's body
Y_V1 = 34.80                       # D1 goes down to In2.Cu here


def pair(plan, layer, width, gap, centre, left, right, bumps=(), start=None):
    """A coupled pair round `centre` (left / right of travel as route.offset). bumps = [(a, b, n, net, extra)]:
    n bumps that add `extra` in all to line `net` between the consecutive centre points a and b, away from the
    other line. start = {net: point}: the line begins exactly there (the ring's track end)."""
    pitch = width + gap
    lines = {left: offset(centre, pitch / 2), right: offset(centre, -pitch / 2)}
    at = lambda q: next(k for k, c in enumerate(centre[:-1]) if math.dist(c, q) < 1e-6)
    for a, b, n, net, extra in sorted(bumps, key=lambda t: -at(t[0])):
        if extra < 1e-6:
            continue
        i = at(a)
        assert math.dist(centre[i + 1], b) < 1e-6, (a, b)
        side = 1 if net == left else -1
        pts = lines[net]
        s, e = pts[i], pts[i + 1]
        cuts = [(s[0] + (e[0] - s[0]) * k / n, s[1] + (e[1] - s[1]) * k / n) for k in range(n + 1)]
        lines[net] = pts[:i] + [q for u, v in zip(cuts, cuts[1:]) for q in bump(u, v, extra / n, side, 0.25)] + pts[i + 2:]
    for net, pts in lines.items():
        if start and net in start:
            assert math.dist(pts[0], start[net]) < 2e-3, (net, pts[0], start[net])
            pts = [start[net]] + pts[1:]
        plan.track(net, layer, width, pts)


def ring_lengths(pad):
    """Track length of each DSI line inside the ring, U1's pad to the exit (the ring's own plan)."""
    have = collections.defaultdict(float)
    for net, _, _, pts in critical.MODULES["p4"].build(pad).tracks:
        if net in EXIT:
            have[net] += length(pts)
    return have


def draw(pad, extra):
    """The group's plan; extra[name] lengthens pair `name` (meander), extra[net] the line `net` alone (bumps)."""
    plan = route.Plan()
    j = {n: pad("J2", n) for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)}
    x0, xc, x1 = (j[3][0] + j[4][0]) / 2, (j[6][0] + j[7][0]) / 2, (j[9][0] + j[10][0]) / 2

    # clock: P on the east (left of travel heading south). South 0.35 mm, south-west under D1 and the flash
    # resistors, south to its vias; the meander bulges west, the bump is for the ring's P/N difference.
    s = ((EXIT["/DSI_CLK_N"][0] + EXIT["/DSI_CLK_P"][0]) / 2, 31.1)
    a, _ = change(plan, "/DSI_CLK_P", "/DSI_CLK_N", (xc, Y_CLK), S, I)
    k = (s[0], 31.45)
    d = (xc, k[1] + k[0] - xc)
    b0, b1, m0, m1 = (xc, d[1] + 0.3), (xc, d[1] + 1.3), (xc, 39.2), (xc, 46.8)
    centre = [s, k, d, b0, b1] + meander(m0, m1, extra["CLK"], -1) + [a]
    pair(plan, INNER, W100_IN, GAP_IN, centre, "/DSI_CLK_P", "/DSI_CLK_N",
         bumps=[(b0, b1, 1, "/DSI_CLK_N", extra["/DSI_CLK_N"]), (b0, b1, 1, "/DSI_CLK_P", extra["/DSI_CLK_P"])],
         start=EXIT)

    # D1: N on the east. F.Cu straight south, down at Y_V1, on In2.Cu east to its lane, round J2's east end.
    s = ((EXIT["/DSI_D1_P"][0] + EXIT["/DSI_D1_N"][0]) / 2, 31.1)
    v1 = (s[0], Y_V1)
    a, b = change(plan, "/DSI_D1_N", "/DSI_D1_P", v1, S, F, I)
    pair(plan, "F.Cu", W100, GAP, [s, a], "/DSI_D1_N", "/DSI_D1_P", start=EXIT)
    r, _ = change(plan, "/DSI_D1_N", "/DSI_D1_P", (x1, Y_UP), N, I)
    k = (b[0], 35.3)
    e = (X_D1, k[1] + X_D1 - k[0])
    b0, b1, m0, m1 = (X_D1, e[1] + 0.3), (X_D1, e[1] + 4.3), (X_D1, e[1] + 4.6), (X_D1, 46.6)
    c1 = 0.5
    corner = [(X_D1, Y_N - c1), (X_D1 - c1, Y_N)]
    centre = ([b, k, e, b0, b1] + meander(m0, m1, extra["D1"], -1) + corner
              + [(x1 + 0.4, Y_N), (x1, Y_N - 0.4), r])
    pair(plan, INNER, W100_IN, GAP_IN, centre, "/DSI_D1_N", "/DSI_D1_P",
         bumps=[(b0, b1, 4, "/DSI_D1_P", extra["/DSI_D1_P"]), (b0, b1, 4, "/DSI_D1_N", extra["/DSI_D1_N"])])

    # D0: N on the east. On In2.Cu east to the outer lane at once, south, round J2's east end outside D1.
    s = ((EXIT["/DSI_D0_P"][0] + EXIT["/DSI_D0_N"][0]) / 2, 31.1)
    r, _ = change(plan, "/DSI_D0_N", "/DSI_D0_P", (x0, Y_UP), N, I)
    k = (s[0], 31.6)
    e = (X_D0, k[1] + X_D0 - k[0])
    b0, b1 = (X_D0, 37.0), (X_D0, 42.5)
    m0, m1 = (X_D0, 43.0), (X_D0, 46.5)
    c0 = 0.9
    centre = ([s, k, e, b0, b1] + meander(m0, m1, extra["D0"], 1) + [(X_D0, Y_S - c0), (X_D0 - c0, Y_S),
              (x0 + 0.5, Y_S), (x0, Y_S - 0.5), r])
    pair(plan, INNER, W100_IN, GAP_IN, centre, "/DSI_D0_N", "/DSI_D0_P",
         bumps=[(b0, b1, 5, "/DSI_D0_P", extra["/DSI_D0_P"]), (b0, b1, 5, "/DSI_D0_N", extra["/DSI_D0_N"])], start=EXIT)

    # F.Cu stubs from the via pairs into the pads
    for nets, pins, x, y in ((("/DSI_D0_N", "/DSI_D0_P"), (3, 4), x0, Y_UP), (("/DSI_D1_N", "/DSI_D1_P"), (9, 10), x1, Y_UP),
                             (("/DSI_CLK_N", "/DSI_CLK_P"), (6, 7), xc, Y_CLK)):
        for net, n, sgn in zip(nets, pins, (-1, 1)):
            plan.track(net, "F.Cu", W100, [(x + sgn * VIA_PITCH / 2, y), j[n]])

    # ground return vias. D1's change: one west, one east of the pair, south of the vias.
    for x, y in ((v1[0] - 0.85, Y_V1 + 0.35), (v1[0] + 0.85, Y_V1 + 0.35)):
        plan.via("GND", x, y, *GVIA)
    # J2: pads 5 and 8 north of the row beside the clock's vias; 2 (with 1), 5, 8, 11 south beside D0's and D1's
    gy_n = Y_CLK - 0.55
    for n in (5, 8):
        x, y = j[n]
        plan.track("GND", "F.Cu", 0.2, [(x, y), (x, gy_n)])
        plan.via("GND", x, gy_n, *GVIA)
    south = {2: ((j[1][0] + j[2][0]) / 2, Y_UP + 0.2), 5: (j[5][0] + 0.2, Y_UP + 0.15), 8: (j[8][0] - 0.2, Y_UP + 0.15),
             11: (j[11][0] + 0.04, Y_UP + 0.3)}
    for n, g in south.items():
        x, y = j[n]
        plan.track("GND", "F.Cu", 0.2, [(x, y), (x, y + 0.45), g])
        plan.via("GND", *g, *GVIA)
    x, y = j[1]
    plan.track("GND", "F.Cu", 0.2, [(x, y), (x, y + 0.45), south[2]])
    return plan


def covered(plan):
    """True if every point of the plan's In2.Cu copper has NO_VIA round it 0.3 mm wide (sampled every 0.1 mm)."""
    inside = lambda x, y: any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in NO_VIA)
    for _, layer, w, pts in plan.tracks:
        if layer != INNER:
            continue
        r = w / 2 + 0.29
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(math.dist(a, b) / 0.1))
            for k in range(n + 1):
                x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
                if not all(inside(x + dx, y + dy) for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r))):
                    return False
    return True


def build(pad):
    ring = ring_lengths(pad)
    zero = collections.defaultdict(float)
    for _ in range(3):
        got = critical.net_lengths(draw(pad, zero))
        tot = {n: ring[n] + got[n] for n in EXIT}
        if max(tot.values()) - min(tot.values()) < 0.005:
            break
        extra = collections.defaultdict(float, zero)
        longest = {}
        for name, (p, n) in PAIRS.items():
            short, long_ = sorted((p, n), key=lambda q: tot[q])
            extra[short] += tot[long_] - tot[short]
            longest[name] = tot[long_]
        top = max(longest.values())
        for name in PAIRS:
            extra[name] += top - longest[name]
        zero = extra
    plan = draw(pad, zero)
    assert covered(plan), "dsi: NO_VIA no longer covers the In2.Cu lanes with 0.3 mm: measure the boxes again"
    got = critical.net_lengths(plan)
    tot = {n: ring[n] + got[n] for n in EXIT}
    print("  dsi: U1 pad to J2 pad", ", ".join(f"{n[5:]} {v:.3f}" for n, v in sorted(tot.items())),
          f"(spread {max(tot.values()) - min(tot.values()):.4f} mm)")
    return plan
