const M = require('./model.js'), fs = require('fs');
// 1. the 90 rows of dock-paths.txt
const rows = fs.readFileSync('../reports/rev-e/dock-paths.txt', 'utf8').split('\n').map(l => l.trim().split(/\s+/)).filter(r => r.length === 12 && /^0\.(85|90)$/.test(r[0]));
let worst = 0; const F = M.L.P4 + M.L.C5 + M.L.PANEL + M.L.IOVCC + M.L.OTHER + M.L.BL;
for (const r of rows) {
  const v = +r[1], vout = Math.abs(v - 5.088) < 1e-3 ? M.VOUT.typ : v, leds = r[4] === '1.21' ? M.LIGHT_LIMIT[1] : +r[4];
  const o = M.dockPath({ vout, wires: [r[2] / 1000, r[3] === 'open' ? null : r[3] / 1000], eff: +r[0], i33: F, phy: M.L.PHY, audio: M.L.AUDIO, leds, effDock: .9, volts: 8.55 });
  [[o.ia, 5], [o.ib, 6], [o.vsys, 7]].forEach(([x, k]) => worst = Math.max(worst, Math.abs(x - r[k]))); [[o.core, 8], [o.j1, 9], [o.sw, 10], [o.ichg, 11]].forEach(([x, k]) => { if (r[k]) worst = Math.max(worst, Math.abs(x - r[k])); });
}
console.log('dock-paths rows', rows.length, 'largest difference', worst.toFixed(4));
// 2. housing() of the project, free air
const P = .843;
for (const w of [1.476, 2.88]) { const t = M.steady({ board: w, panel: P, base: 0, light: 0 }, false, 'hot'); console.log('free', w, 'W: board', t.B.toFixed(1), 'panel', t.P.toFixed(1), 'rear', t.R.toFixed(1), 'front', t.front.toFixed(1)); }
// 3. docked cases
for (const [n, q] of [['idle, light off', { board: 1.2, panel: P, base: .17, light: 0 }], ['nominal, one colour', { board: 1.48, panel: P, base: .33, light: .8 * 3.05 }], ['full load, white 1 A', { board: 2.9, panel: P, base: .55, light: .8 * 5.09 }]])
  for (const s of ['cool', 'hot']) { const t = M.steady(q, true, s), f = M.steady(q, false, s); console.log(n.padEnd(22), s, Object.entries(t).map(([k, v]) => k + ' ' + v.toFixed(0)).join('  '), '| alone B', f.B.toFixed(0)); }
console.log(M.dockG(M.SETS.cool), M.dockG(M.SETS.hot));
