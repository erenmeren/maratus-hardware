/* States -> currents -> voltages, limits and temperatures. Average numbers feed the heat, peaks feed the supply. ASSUMED values are marked in the page. */
const Power = (() => {
  const L = Model.L;
  // amperes at 3.3 V: [P4, C5 on Wi-Fi, C5 on Ethernet], backlight share, panel logic
  const ST = { off: null, boot: [.110, .120, .043, 1], setup: [.116, .091, .043, 1], choose: [.116, .120, .043, 1], phone: [.116, .120, .043, 1], usb: [.116, .091, .043, 1], joining: [.116, .120, .043, 1], done: [.116, .091, .043, 1], idle: [.116, .091, .043, 1], offline: [.116, .120, .120, 1], sleep: [.056, .091, .043, 0], qr: [.116, .095, .043, 1], pinned: [.116, .091, .043, 1], processing: [.210, .120, .043, 1], sent: [.116, .091, .043, 1], error: [.116, .120, .120, 1], paused: [.116, .091, .043, 1], update: [.210, .198, .043, 1], stress: [.293, .227, .227, 1], hold: [.056, .043, .043, 0] };
  const SHORT = ['update', 'choose', 'phone', 'usb', 'joining', 'done'], LED = { off: 0, one: .6, rainbow: .9, white: 1.0 }, WARN = .07;  // hot: red at 10 % blinks half of the time, 0.03 A, and the LEDs' chips
  const SRC = { dock18: { dock: 1, name: 'Dock, 18 W PD charger' }, dock5: { dock: 1, name: 'Dock, charger without 9 V' }, usb3: { cap: 3, name: "The Core's USB-C, 3 A" }, usb15: { cap: 1.5, name: "The Core's USB-C, 1.5 A" }, usb05: { cap: .5, name: 'Computer port, 0.5 A' }, both: { dock: 1, name: "Dock and the Core's USB-C" }, none: { name: 'Not plugged in' } };
  const docked = c => !!(SRC[c.power].dock || (c.power === 'none' && c.docked));
  const powered = c => c.power !== 'none' && c.power !== 'dock5';
  const quiet = c => c.audio !== 'off' && !docked(c) && SRC[c.power].cap < 3;      // the specification's -6 dB rule
  function amps(c, state) {
    const s = ST[state]; if (!s || !powered(c)) return null; const eth = c.net === 'eth' && docked(c), st = c.load && !['boot', 'sleep', 'hold', 'setup', 'choose', 'phone', 'usb', 'joining', 'done'].includes(state) ? ST.stress : s, au = state === 'hold' ? 'off' : c.audio, q = quiet(c);
    const leds = docked(c) && state !== 'hold' && state !== 'boot' ? (c.dim ? Math.min(WARN, LED[c.light]) : LED[c.light]) : 0, sl = state === 'sleep' || state === 'hold';
    return { p4: st[0], c5: eth ? st[2] : st[1], bl: s[3] * (c.dim || 1), panel: sl ? .003 : .035, other: .02, phy: eth ? .080 : .060, audio: { off: 0, speech: .03, tone: .09 }[au] * (q ? .25 : 1), leds: c.fault === 'short' && leds ? 0 : leds,
      peak: { p4: sl ? .150 : L.P4, c5: eth && !c.load ? .100 : L.C5, bl: s[3] * (c.dim || 1) * L.BL, panel: L.PANEL + L.IOVCC, other: L.OTHER, phy: L.PHY, audio: au === 'off' ? 0 : q ? .150 : au === 'tone' ? L.AUDIO : .30, leds: c.fault === 'short' && leds ? Model.LIGHT_LIMIT[1] : leds } };
  }
  function path(c, i33, phy, audio, leds, peak) {
    const w = c.worst && peak;
    if (docked(c)) return Model.dockPath({ vout: w ? Model.VOUT.low : Model.VOUT.typ, wires: c.fault === 'wire' ? [.05, null] : [.05, .05], eff: w ? .85 : peak ? .90 : .93, i33, phy, audio, leds, effDock: peak ? .90 : .95, volts: w ? 8.55 : 9 });
    return Model.usbPath({ volts: w ? 4.75 : 5.0, eff: w ? .85 : peak ? .90 : .93, i33, phy, audio });
  }
  const BL = .283;                                                         // 0.744 W of LEDs plus 0.19 W lost, at 3.3 V
  function solve(c, state) {
    const a = amps(c, state); if (!a) return null; const p = a.peak;
    const avg = path(c, a.p4 + a.c5 + a.bl * BL + a.panel + a.other, a.phy, a.audio, a.leds, false), pk = path(c, p.p4 + p.c5 + p.bl + p.panel + p.other, p.phy, p.audio, p.leds, true);
    const i33 = a.p4 + a.c5 + a.bl * BL + a.panel + a.other, conv = 3.3 * i33 * (1 / .93 - 1), coil = .0387 * i33 * i33;
    const heat = { U1: 3.3 * a.p4 * .92 + .02, U2: 3.3 * a.c5, U3: c.load ? .05 : .02, U4: 3.3 * a.p4 * .08, U6: .1 * avg.core * avg.core, U7: a.phy > .07 ? .198 : .15, U17: Math.max(0, avg.vsys - 3.3) * a.phy, L101: coil, U13: Math.max(.01, conv - coil), U8: .09 * a.bl, L401: .07 * a.bl, D401: .02 * a.bl, R409: .01 * a.bl, U19: .12 * a.audio * 5 + (a.audio ? .01 : 0) };
    let board = .88 * a.audio * 5; for (const k in heat) board += heat[k]; const d = docked(c);
    const lossU9 = d ? 5.09 * avg.core * (1 / .95 - 1) + .01 : 0, lossU10 = d && a.leds ? 5.09 * a.leds * (1 / .95 - 1) + .01 : 0;
    return { a, avg, pk, heat, base: { U11: d ? L.SWITCH * avg.ichg * avg.ichg : 0, U9: lossU9 * .8, L1: lossU9 * .2, U10: lossU10 * .8, L2: lossU10 * .2, U8: d ? .02 : 0 }, q: { board, panel: a.bl ? .099 + .744 * a.bl : .012, base: lossU9 + lossU10 + (d ? .02 + L.SWITCH * avg.ichg * avg.ichg : 0), light: .8 * 5.09 * a.leds }, watts: d ? avg.ichg * 9 : avg.ichg * 5, docked: d };
  }
  /* the warmest places over the room, from the lumped temperatures T and the maps' spread */
  function spots(s, T) { const m = Heat.at('core', s.heat, 'U1'), b = Heat.peak('base', s.base), j = Heat.at('base', s.base, 'J2'); return { p4: T.B + m.spot - m.mean + 6 * s.heat.U1, board: T.B, panel: T.P, glass: T.front, rear: T.R, base: s.docked ? T.E + b.max - b.mean : null, rj45: s.docked ? T.E + j.spot - j.mean : null, strip: s.docked ? T.S : null, air: s.docked ? T.A : null }; }
  function temps(c, state) {
    const s = solve(c, state); if (!s) return null; const r = {}, short = SHORT.includes(state) && !c.load, before = short && solve(c, 'idle');   // an update or the set-up lasts minutes, not hours: ten minutes of it after a long idle time
    for (const k of ['cool', 'mid', 'hot']) { let t = Model.steady((before || s).q, s.docked, k); if (short) for (let i = 0; i < 60; i++) t = Model.heatStep(t, s.q, s.docked, k, 10); r[k] = spots(s, t); } return r;
  }
  /* verdict: level 0 fine, 1 look, 2 breaks, 3 off */
  function judge(c, state, T) {
    const out = [], add = (l, t) => out.push({ l, t }), src = SRC[c.power]; if (c.power === 'none') return { level: 3, items: [{ l: 3, t: 'No power. There is no battery inside, so the Core is completely off.' }] };
    if (c.power === 'dock5') return { level: 3, items: [{ l: 3, t: 'The charger gives no 9 V. The input switch opens above 7 V only, so Core and light stay off. Nothing is damaged.' }] };
    const s = solve(c, state); if (!s) return { level: 3, items: [{ l: 3, t: 'Off' }] }; const p = s.pk;
    if (s.docked) { if (p.ichg > L.PD_AMPS) add(c.fault === 'short' ? 1 : 2, `The charger has to give ${nf(p.ichg)} A, its limit is 2 A.`); if (p.core > L.CORE_LIMIT) add(2, `The Core draws ${nf(p.core)} A, its input limit is 2 A.`); if (Math.max(p.ia, p.ib) > L.WIRE_LIMIT) add(2, 'More than 2 A go through one wire.'); }
    else { if (p.core > src.cap) add(s.avg.core > src.cap ? 2 : src.cap < 1 ? 2 : 1, `The peak current is ${nf(p.core)} A, the source promises ${nf(src.cap, 1)} A.` + (s.avg.core > src.cap * .85 ? ` The average is ${nf(s.avg.core)} A.` : '')); }
    if (p.vsys < 3.27) add(2, `The Core's supply falls to ${nf(p.vsys)} V, it needs 3.27 V: it restarts.`);
    if (state === 'hold') add(1, 'The heat protection is working: screen, sound and light are off, the board is cooling.'); if (c.fault === 'short' && c.light !== 'off' && s.docked) add(1, 'The light switch cuts between 1.02 and 1.21 A. The light goes off, the Core learns of it over a line of its own and is not affected otherwise.'); if (c.fault === 'wire' && s.docked) add(1, `One wire is broken: all the current (${nf(p.core)} A) goes through the other one, its limit is 2 A.`); if (quiet(c)) add(0, 'The source does not give 3 A, so the sound is limited to −6 dB.');
    if (T) { const long = SHORT.includes(state) && !c.load ? 'after ten minutes' : 'after hours', m = c.room + T.mid.p4, h = c.room + T.hot.p4; if (c.dim) add(1, 'The room is very hot: the light blinks a weak red, the screen is at 40 % and says so. Both come back by themselves when the room cools.'); if (m >= 95) add(2, `The processor gets to about ${nf(m, 0)} °C ${long}: first the light goes off and the screen dims, if that is not enough everything goes off at 95 °C.`); else if (h >= 90 && !c.dim) add(1, `The processor gets to ${nf(m, 0)} °C ${long}, ${nf(h, 0)} °C in a bad case: at 90 °C the light goes off and the screen dims.`); else if (m >= 85) add(1, `The processor gets to about ${nf(m, 0)} °C ${long}: at 85 °C background work is reduced.`);
      if (T.mid.rj45 != null) { const b = c.room + T.mid.rj45, bh = c.room + T.hot.rj45; if (bh > 85) add(1, `The Dock's Ethernet socket gets to ${nf(b, 0)} °C after hours, ${nf(bh, 0)} °C in a bad case. Its limit is 85 °C.`); } if (c.room + T.mid.panel > 85) add(2, 'The screen goes over its limit of 85 °C.'); }
    const level = out.reduce((a, b) => Math.max(a, b.l), 0); if (!out.some(o => o.l)) out.unshift({ l: 0, t: 'All values are within their limits.' }); return { level, items: out };
  }
  return { SRC, ST, LED, solve, temps, spots, judge, docked, powered, quiet, amps };
})();
/* unit heat maps, added in the browser */
const Heat = (() => {
  let D = null; const load = d => { D = d; for (const b in d) for (const r in d[b].maps) { const m = d[b].maps[r], raw = Uint8Array.from(atob(m.d), c => c.charCodeAt(0)); m.v = new Float32Array(raw.length); for (let i = 0; i < raw.length; i++) m.v[i] = raw[i] === 0 ? NaN : m.lo + (raw[i] - 1) / 254 * (m.hi - m.lo); } };
  function map(b, w) { const q = D[b], n = q.nx * q.ny, o = new Float32Array(n); for (const r in q.maps) { const k = w[r] || 0; if (!k && r !== q.first) continue; const v = q.maps[r].v; for (let i = 0; i < n; i++) o[i] += k * v[i]; } return o; }
  function stat(o) { let s = 0, n = 0, m = -1; for (const v of o) if (v === v) { s += v; n++; if (v > m) m = v; } return { mean: s / n, max: m }; }
  function at(b, w, ref) { const q = D[b]; let mean = 0, spot = 0; for (const r in q.maps) { const k = w[r] || 0; mean += k * q.maps[r].mean; spot += k * q.maps[r].at[ref]; } return { mean, spot }; }
  const memo = {}; function peak(b, w) { const key = b + JSON.stringify(w); if (!memo[key]) memo[key] = stat(map(b, w)); return memo[key]; }
  return { load, map, stat, at, peak, get D() { return D; } };
})();
if (typeof module !== 'undefined') module.exports = { Power, Heat };
