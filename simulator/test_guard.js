// The heat policy on the lumped heat model: every room, three cooling assumptions, several loads. It must not swing, and light and screen must come back.
process.chdir(__dirname); const fs = require('fs'); global.Model = require('./model.js'); global.nf = (v, d = 2) => Number(v).toFixed(d); global.atob = s => Buffer.from(s, 'base64').toString('binary');
const { Power, Heat } = require('./power.js'); global.Heat = Heat; Heat.load(JSON.parse(fs.readFileSync('data/heat.json'))); const { Guard: G } = require('./guard.js');
const base = { net: 'wifi', audio: 'off', fault: 'none', worst: false, load: false }, DT = 5, memo = {};
const sol = (c, m) => { const k = c.power + c.light + c.load + (m === G.HOLD ? 3 : m === G.HOT ? 2 : 0); return memo[k] || (memo[k] = Power.solve(Object.assign({}, c, m === G.HOT ? { dim: G.DIM } : {}), m === G.HOLD ? 'hold' : 'qr')); };
function run(c, set, room, hours, T) {
  const s = G.start(), log = []; T = T || { B: 0, P: 0, R: 0, A: 0, E: 0, S: 0, front: 0 }; let peak = 0, strip = 0, share = [0, 0, 0, 0], n = 0;
  for (let t = 0; t < hours * 3600; t += DT) { const r = room(t / 3600), q = sol(c, s.mode); T = Model.heatStep(T, q.q, q.docked, set, DT); const x = Power.spots(q, T), p4 = r + x.p4, dock = q.docked ? r + x.air : null, was = s.mode;
    for (let i = 0; i < DT; i++) G.sample(s, p4, dock); if (s.mode !== was) log.push([t / 3600, was, s.mode]); if (t > hours * 1800) { peak = Math.max(peak, p4); strip = Math.max(strip, q.docked ? r + x.strip : 0); share[s.mode]++; n++; } }
  return { log, peak, strip, share: share.map(v => v / n), mode: s.mode };
}
const cases = [['Dock, rainbow', { power: 'dock18', light: 'rainbow' }], ['Dock, one colour', { power: 'dock18', light: 'one' }], ['Dock, white', { power: 'dock18', light: 'white' }], ['Dock, light off', { power: 'dock18', light: 'off' }], ['Dock, white, everything at full load', { power: 'dock18', light: 'white', load: true }], ['Core alone', { power: 'usb3', light: 'off' }], ['Core alone, full load', { power: 'usb3', light: 'off', load: true }]];
let bad = 0; const name = ['on', 'on*', 'HOT', 'STOP'];
console.log('Mode after 6 h in a steady room (cool/mid/hot cooling), changes per hour in the last 3 h if any, * = background work reduced');
for (const [n, c] of cases) { const row = []; for (const room of [25, 30, 35, 40, 45, 50, 55]) { const cell = []; for (const set of ['cool', 'mid', 'hot']) { const r = run(Object.assign({}, base, c), set, () => room, 6), sw = r.log.filter(l => l[0] > 3).length / 3; if (sw > (c.load ? 8 : 0)) bad++; cell.push(name[r.mode] + (sw ? '(' + sw.toFixed(1) + ')' : '')); if (room === 50 && !c.load) row.p = (row.p || '') + ` ${r.peak.toFixed(0)}/${r.strip.toFixed(0)}`; } row.push(room + ': ' + cell.join('/')); } console.log(n.padEnd(38), row.join('  '), ' P4/strip at 50:', row.p || '-'); }
console.log('\nA hot day: 25 C, up to 50 C within 3 h, 4 h there, back to 25 C within 3 h');
const day = h => h < 2 ? 25 : h < 5 ? 25 + 25 * (h - 2) / 3 : h < 9 ? 50 : h < 12 ? 50 - 25 * (h - 9) / 3 : 25;
for (const set of ['cool', 'mid', 'hot']) { const r = run(Object.assign({}, base, cases[0][1]), set, day, 16); console.log(set.padEnd(5), r.log.map(l => `${l[0].toFixed(1)} h (room ${day(l[0]).toFixed(0)}): ${name[l[1]]} -> ${name[l[2]]}`).join(', '), r.mode === G.RUN ? 'light and screen are back' : 'NOT BACK'); if (r.mode !== G.RUN || r.log.filter(l => l[2] === G.HOT).length !== 1) bad++; }
console.log(bad ? `FAIL ${bad}` : 'PASS'); process.exit(bad ? 1 : 0);
