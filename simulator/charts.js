/* Line charts: 2 px lines, one axis, crosshair with all series, legend for two or more. */
const nf = (v, d = 2) => Number(v).toLocaleString('tr-TR', { minimumFractionDigits: d, maximumFractionDigits: d });
const Chart = (() => {
  const NS = 'http://www.w3.org/2000/svg', el = (n, a, p) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
  function ticks(lo, hi, n) { const s = (hi - lo) / n, m = Math.pow(10, Math.floor(Math.log10(s))), q = [1, 2, 2.5, 5, 10].map(k => k * m).find(k => k >= s * .999), r = []; for (let v = Math.ceil(lo / q - 1e-9) * q; v <= hi + q * 1e-6; v += q) r.push(+v.toFixed(10)); r.step = q; return r; }
  const dec = q => Math.max(0, Math.min(3, -Math.floor(Math.log10(q) + 1e-9) + (/^[^1-9]*25/.test(q.toFixed(6)) ? 1 : 0)));
  /* o: {title, unit, x:{unit,label,min,max}, y:{min,max}, series:[{name,color,x,y,lo,hi}], refs:[{y,label}], marks:[{x,label}], height} */
  function line(host, o) {
    host.replaceChildren(); host.classList.add('chart'); const head = document.createElement('div'); head.className = 'ct'; const h = document.createElement('strong'); h.textContent = o.title; head.append(h);
    if (o.series.length > 1) { const lg = document.createElement('span'); lg.className = 'legend'; o.series.forEach(s => { const i = document.createElement('span'); const k = document.createElement('i'); k.style.background = `var(${s.color})`; i.append(k, s.name); lg.append(i); }); head.append(lg); } host.append(head);
    const wrap = document.createElement('div'); wrap.className = 'cw'; host.append(wrap); const tip = document.createElement('div'); tip.className = 'tip'; tip.hidden = true;
    const draw = () => {
      const W = Math.max(280, wrap.clientWidth || 640), H = o.height || 240, m = { l: 52, r: 14, t: o.marks && o.marks.length ? 30 : 12, b: 40 }; wrap.replaceChildren();
      const s = el('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': o.title }, wrap); wrap.append(tip);
      let y0 = o.y && o.y.min != null ? o.y.min : Infinity, y1 = o.y && o.y.max != null ? o.y.max : -Infinity; if (y0 === Infinity || y1 === -Infinity) { let a = Infinity, b = -Infinity; for (const q of o.series) for (const v of (q.lo || []).concat(q.hi || [], q.y)) { if (v < a) a = v; if (v > b) b = v; } for (const r of o.refs || []) { if (r.y < a) a = r.y; if (r.y > b) b = r.y; } const p = (b - a) * .08 || .1; if (y0 === Infinity) y0 = a - p; if (y1 === -Infinity) y1 = b + p; }
      const x0 = o.x.min, x1 = o.x.max, X = v => m.l + (v - x0) / (x1 - x0) * (W - m.l - m.r), Y = v => H - m.b - (v - y0) / (y1 - y0) * (H - m.t - m.b);
      const yt = ticks(y0, y1, 4), xt = ticks(x0, x1, W < 480 ? 4 : 7); for (const v of yt) { el('line', { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), class: 'grid' }, s); el('text', { x: m.l - 7, y: Y(v) + 4, class: 'tk', 'text-anchor': 'end' }, s).textContent = nf(v, dec(yt.step)); }
      for (const v of xt) el('text', { x: X(v), y: H - m.b + 18, class: 'tk', 'text-anchor': 'middle' }, s).textContent = nf(v, dec(xt.step)); el('line', { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, class: 'axis' }, s); el('text', { x: W - m.r, y: H - 5, class: 'tk', 'text-anchor': 'end' }, s).textContent = o.x.label;
      const id = 'c' + Math.random().toString(36).slice(2), cp = el('clipPath', { id }, el('defs', {}, s)); el('rect', { x: m.l, y: m.t - 4, width: W - m.l - m.r, height: H - m.t - m.b + 8 }, cp); const G = el('g', { 'clip-path': `url(#${id})` }, s);
      for (const k of o.marks || []) { el('line', { x1: X(k.x), x2: X(k.x), y1: m.t - 6, y2: H - m.b, class: 'mark' }, s); const right = X(k.x) > W - 130; el('text', { x: X(k.x) + (right ? -4 : 4), y: m.t - 12, class: 'mk', 'text-anchor': right ? 'end' : 'start' }, s).textContent = k.label; }
      for (const q of o.series) { if (q.lo) { let d = ''; q.x.forEach((v, i) => d += (i ? 'L' : 'M') + X(v).toFixed(1) + ' ' + Y(q.hi[i]).toFixed(1)); for (let i = q.x.length - 1; i >= 0; i--) d += 'L' + X(q.x[i]).toFixed(1) + ' ' + Y(q.lo[i]).toFixed(1); el('path', { d: d + 'Z', fill: `var(${q.color})`, opacity: .13 }, G); } }
      for (const r of o.refs || []) { if (r.y < y0 || r.y > y1) continue; el('line', { x1: m.l, x2: W - m.r, y1: Y(r.y), y2: Y(r.y), class: 'ref' }, s); el('text', { x: W - m.r - 2, y: Y(r.y) - 5, class: 'mk', 'text-anchor': 'end' }, s).textContent = r.label; }
      for (const q of o.series) { let d = ''; q.x.forEach((v, i) => { if (v >= x0 - (x1 - x0) * .02 && v <= x1 + (x1 - x0) * .02) d += (d ? 'L' : 'M') + X(v).toFixed(1) + ' ' + Y(q.y[i]).toFixed(1); }); el('path', { d, class: 'ln', stroke: `var(${q.color})` }, G); }
      const ch = el('line', { y1: m.t, y2: H - m.b, class: 'cross', visibility: 'hidden' }, s), dots = o.series.map(q => el('circle', { r: 4.5, fill: `var(${q.color})`, class: 'dot', visibility: 'hidden' }, s));
      const at = (arr, v) => { let a = 0, b = arr.length - 1; while (b - a > 1) { const c = (a + b) >> 1; arr[c] < v ? a = c : b = c; } return v - arr[a] < arr[b] - v ? a : b; };
      const move = cx => { const v = x0 + (cx - m.l) / (W - m.l - m.r) * (x1 - x0); if (v < x0 || v > x1) return hide(); ch.setAttribute('x1', cx); ch.setAttribute('x2', cx); ch.setAttribute('visibility', 'visible'); tip.hidden = false; tip.replaceChildren(); const t = document.createElement('div'); t.className = 'tx'; t.textContent = nf(v, dec(xt.step) + 1) + ' ' + o.x.unit; tip.append(t);
        o.series.forEach((q, i) => { const k = at(q.x, v); dots[i].setAttribute('cx', X(q.x[k])); dots[i].setAttribute('cy', Y(q.y[k])); dots[i].setAttribute('visibility', q.y[k] >= y0 && q.y[k] <= y1 ? 'visible' : 'hidden'); const r = document.createElement('div'), c = document.createElement('i'), b = document.createElement('b'); c.style.background = `var(${q.color})`; b.textContent = nf(q.y[k], o.digits == null ? 3 : o.digits) + ' ' + o.unit; r.append(c, b, ' ' + (q.lo ? `${q.name} (${nf(q.lo[k], 0)}–${nf(q.hi[k], 0)})` : q.name)); tip.append(r); });
        const w = tip.offsetWidth; tip.style.left = Math.min(W - w - 4, Math.max(4, cx + (cx > W * .6 ? -w - 12 : 12))) + 'px'; tip.style.top = m.t + 'px'; };
      const hide = () => { tip.hidden = true; ch.setAttribute('visibility', 'hidden'); dots.forEach(d => d.setAttribute('visibility', 'hidden')); };
      s.addEventListener('pointermove', e => move(e.clientX - s.getBoundingClientRect().left)); s.addEventListener('pointerdown', e => move(e.clientX - s.getBoundingClientRect().left)); s.addEventListener('pointerleave', hide);
      s.setAttribute('tabindex', '0'); let kx = W / 2; s.addEventListener('keydown', e => { if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); kx = Math.max(m.l, Math.min(W - m.r, kx + (e.key === 'ArrowLeft' ? -8 : 8))); move(kx); } }); s.addEventListener('blur', hide);
    };
    draw(); if (host._ro) host._ro.disconnect(); let w = wrap.clientWidth; host._ro = new ResizeObserver(() => { if (Math.abs(wrap.clientWidth - w) > 3) { w = wrap.clientWidth; draw(); } }); host._ro.observe(wrap);
  }
  return { line };
})();
