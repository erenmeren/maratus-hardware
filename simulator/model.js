/* Maratus simulator: supply, current and heat. Numbers from tools/revd_limits.py, revd_paths.py, check_transient.py, check_thermal.py,
   revd_light.py and the data sheets; what is assumed is marked. Works in the page and in node. */
(function (root) {
'use strict';
const L = { PHY: .080, P4: .430, C5: .403, PANEL: .030, IOVCC: .005, OTHER: .050, BL: .310, AUDIO: .500, LIGHT: 1.0,
  CORE_LIMIT: 2.0, WIRE_LIMIT: 2, CONV_LIMIT: 3, PD_AMPS: 2, CABLE: .25, SWITCH: .045, COPPER: .00330, PATH: [.00891, .00902], FIXED: .175 };
const FB = [53.6, 10], VOUT = { low: 4.920, typ: .8 * (1 + 53.6 / 10), high: 5.260 }, LIGHT_LIMIT = [25.23 / Math.pow(23.2 * 1.01, 1.016), 22.98 / Math.pow(23.2 * .99, .94)];
const load5 = (vsys, eff, i33, phy, audio) => phy + audio + 3.3 * i33 / (eff * vsys);
function charger(watts, volts) {        // behind the cable and the Dock's input switch U11
  const r = L.CABLE + L.SWITCH, d = volts * volts - 4 * r * watts; if (d < 0) return { i: Infinity, v: 0, sw: 0 };
  const i = (volts - Math.sqrt(d)) / (2 * r); return { i, v: volts - L.CABLE * i, sw: volts - r * i };
}
function dockPath({ vout, wires, eff, i33, phy, audio, leds, effDock, volts }) {
  const ra = L.PATH[0] + wires[0], rb = wires[1] == null ? 1e6 : L.PATH[1] + wires[1];
  const r = L.COPPER + L.FIXED + ra * rb / (ra + rb);
  let i = 1, vsys = vout;
  for (let k = 0; k < 40; k++) { vsys = vout - i * r; i = load5(vsys, eff, i33, phy, audio); }
  const c = charger(vout * (i + leds) / effDock, volts);
  return { vsys, core: i, ia: i * rb / (ra + rb), ib: i * ra / (ra + rb), j1: c.v, sw: c.sw, ichg: c.i };
}
function usbPath({ volts, eff, i33, phy, audio }) {        // the Core's own USB-C: cable 0.25 ohm, mux U6 0.085 ohm (tps2121, nominal)
  let i = 1, v = volts;
  for (let k = 0; k < 60; k++) { v = volts - i * (L.CABLE + .085); i = load5(Math.max(v, 1.5), eff, i33, phy, audio); }
  return { vsys: v, core: i, j1: volts - i * L.CABLE, ichg: i };
}
/* ---- heat --------------------------------------------------------------------------------------------------------------- */
const G = { ab: .074 * .0732, ap: .077 * .080, KA: .026, KW: .2, KP: .5, EPS: .9, STAND: 4.0, FLOOR: 1.6, PART: 4.0, GAP: .5, PT: 2.3, LENS: 1.0 };
const rad = 4 * 5.67e-8 * Math.pow(310, 3), gap = mm => (G.KA / (mm * 1e-3) + rad / (2 / G.EPS - 1)) * G.ab;
const film = (dt, mm) => 1.42 * Math.pow(Math.max(dt, .1) / (mm * 1e-3), .25) + G.EPS * rad;
const gBP = gap(G.PART + G.GAP), gBR = 1 / (1 / gap(G.STAND) + G.FLOOR * 1e-3 / (G.KW * G.ab));
const gPlens = G.KP * G.ap / ((G.PT + G.LENS) * 1e-3);
/* two sets: cool (more air, side walls carry heat too) and hot (the project's own model: no side walls) */
const SETS = {
  cool: { film: 12, inner: 10, plate: 9, side: [1.35, 1.2], extra: .006 },
  mid: { film: 10, inner: 8, plate: 7, side: [1.18, 1.1], extra: .003 },
  hot: { film: 8, inner: 6, plate: 5, side: [1, 1], extra: 0 } };
const RING = .334, CH = .005, WALL = .0022, SLOTS = 6 * .026, REACH = .025, KT = 200 * .1e-3, SIDE = 11159e-6, BOTTOM = 7602e-6, BASE = 1640e-6;
function dockG(s) {
  const f = s.film, fin = Math.sqrt(G.KW * WALL / f), thr = f / (1 + f * WALL / G.KW), m = Math.sqrt((thr + f / 2) / KT), e = Math.tanh(m * REACH) / (m * REACH);
  const free = Math.max(0, SIDE - RING * (CH + 2 * fin) - SLOTS * e * (REACH - fin));
  return { SO: RING * (CH + 2 * fin) * thr + SLOTS * e * (REACH - fin) * thr, SA: SLOTS * e * REACH * f,
    AO: free / (1 / s.inner + WALL / G.KW + 1 / f) + BOTTOM / (1 / s.inner + WALL / G.KW + .0015 / G.KA + .1),   // sides, and the plate over a table
    RA: G.ab / (.0002 / G.KA + WALL / G.KW + 1 / s.inner), EA: 2 * s.plate * BASE + s.extra };
}
const CAP = { B: 25, P: 36, R: 36, A: 45, E: 16, S: 45 };     // J/K, from volumes and usual densities: ASSUMED
/* q: watts {board, panel, base, light}; docked: Core on the Dock. T: kelvin over the room. dt null: steady state */
function heatStep(T, q, docked, set, dt) {
  const s = SETS[set], d = dockG(s), N = ['B', 'P', 'R', 'A', 'E', 'S'], n = 6, M = N.map(() => Array(n).fill(0)), y = Array(n).fill(0);
  const k = { B: 0, P: 1, R: 2, A: 3, E: 4, S: 5 }, link = (a, b, g) => { M[k[a]][k[a]] += g; M[k[b]][k[b]] += g; M[k[a]][k[b]] -= g; M[k[b]][k[a]] -= g; }, out = (a, g) => { M[k[a]][k[a]] += g; };
  const front = T.P * gPlens / (gPlens + film(T.front || 5, 80) * G.ap * s.side[1]);
  link('B', 'P', gBP); link('B', 'R', gBR);
  out('P', 1 / (1 / gPlens + 1 / (film(front, 80) * G.ap * s.side[1])));
  if (docked) { link('R', 'A', d.RA); out('R', film(T.R, 73.2) * G.ab * (s.side[0] - 1)); } else out('R', film(T.R, 73.2) * G.ab * s.side[0]);
  out('A', d.AO); link('E', 'A', d.EA); link('S', 'A', d.SA); out('S', d.SO);
  y[0] = q.board; y[1] = q.panel; y[4] = q.base; y[5] = q.light;
  if (dt) N.forEach((a, i) => { M[i][i] += CAP[a] / dt; y[i] += CAP[a] / dt * T[a]; });
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) { const f = M[j][i] / M[i][i]; if (f) { for (let c = i; c < n; c++) M[j][c] -= f * M[i][c]; y[j] -= f * y[i]; } }
  for (let i = n - 1; i >= 0; i--) { for (let c = i + 1; c < n; c++) y[i] -= M[i][c] * y[c]; y[i] /= M[i][i]; }
  const r = {}; N.forEach((a, i) => r[a] = y[i]); r.front = r.P * gPlens / (gPlens + film(front, 80) * G.ap * s.side[1]); return r;
}
const cold = () => ({ B: 0, P: 0, R: 0, A: 0, E: 0, S: 0, front: 0 });
function steady(q, docked, set) { let T = { B: 10, P: 10, R: 10, A: 10, E: 10, S: 10, front: 8 }; for (let i = 0; i < 60; i++) T = heatStep(T, q, docked, set, null); return T; }
const M = { L, VOUT, LIGHT_LIMIT, load5, charger, dockPath, usbPath, heatStep, steady, cold, SETS, dockG };
if (typeof module !== 'undefined') module.exports = M; else root.Model = M;
})(typeof window !== 'undefined' ? window : globalThis);
