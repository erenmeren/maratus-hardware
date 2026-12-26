/* What the 480 x 480 panel shows: the firmware's default screens (maratus-firmware 0.20, layouts of maratus-admin), scaled from 720 to 480. */
const Screen = (() => {
  const W = 480, BG = '#E8A33D', INK = '#111827', F = s => (s * W / 720).toFixed(1) + 'px';
  const cv = document.createElement('canvas'); cv.width = cv.height = W; const g = cv.getContext('2d');
  let qrKey = '', qrMods = null;
  function qr(url) { if (qrKey !== url) { qrKey = url; qrMods = null; try { const q = qrcode(0, 'M'); q.addData(unescape(encodeURIComponent(url)), 'Byte'); q.make(); const n = q.getModuleCount(); qrMods = { n, on: (r, c) => q.isDark(r, c) }; } catch (e) { qrMods = null; } } return qrMods; }
  function drawQR(url, x, y, s) { const q = qr(url); x *= W; y *= W; s *= W; g.fillStyle = '#fff'; const r = 10; g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + s, y, x + s, y + s, r); g.arcTo(x + s, y + s, x, y + s, r); g.arcTo(x, y + s, x, y, r); g.arcTo(x, y, x + s, y, r); g.fill(); if (!q) return;
    const m = Math.floor(s / (q.n + 8)), o = Math.round((s - m * q.n) / 2); g.fillStyle = '#111111'; for (let i = 0; i < q.n; i++) for (let j = 0; j < q.n; j++) if (q.on(i, j)) g.fillRect(Math.round(x) + o + j * m, Math.round(y) + o + i * m, m, m); }
  function txt(s, y, size, o = {}) { g.font = (o.bold ? '700 ' : '400 ') + F(size) + ' "Device", sans-serif'; g.fillStyle = INK; g.globalAlpha = o.a || 1; g.textAlign = o.align || 'center'; g.textBaseline = 'middle'; g.fillText(s, (o.x == null ? .5 : o.x) * W, y * W); g.globalAlpha = 1; }
  function bars(level) { const x = .82 * W, y = .04 * W, w = .1 * W, h = .06 * W, b = w / 6.2; for (let i = 0; i < 4; i++) { const hh = h * (.34 + .22 * i); g.globalAlpha = i < level ? 1 : .22; g.fillStyle = INK; g.fillRect(x + i * b * 1.6, y + h - hh, b, hh); } g.globalAlpha = 1; }
  function icon(kind, cy) { const x = W / 2, y = cy * W; g.strokeStyle = INK; g.lineWidth = 9; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath();
    if (kind === 'ok') { g.arc(x, y, 38, 0, 7); g.moveTo(x - 17, y + 2); g.lineTo(x - 4, y + 15); g.lineTo(x + 19, y - 13); }
    else if (kind === 'bad') { g.arc(x, y, 38, 0, 7); g.moveTo(x - 14, y - 14); g.lineTo(x + 14, y + 14); g.moveTo(x + 14, y - 14); g.lineTo(x - 14, y + 14); }
    else if (kind === 'net') { for (const r of [16, 32, 48]) { g.moveTo(x + r * Math.cos(-2.3), y + 26 + r * Math.sin(-2.3)); g.arc(x, y + 26, r, -2.3, -.84); } g.moveTo(x - 36, y - 30); g.lineTo(x + 36, y + 36); }
    else { g.arc(x, y, 38, 0, 7); g.moveTo(x - 10, y - 14); g.lineTo(x - 10, y + 14); g.moveTo(x + 10, y - 14); g.lineTo(x + 10, y + 14); } g.stroke(); }
  const col = c => { g.fillStyle = g.strokeStyle = c; };
  function box(x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
  function line(s, x, y, size, c, bold) { g.font = (bold ? '700 ' : '400 ') + size + 'px "Device", sans-serif'; g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillStyle = c; g.fillText(s, x, y); }
  function gear(kind, x, y, c) { col(c); g.lineWidth = 4; g.lineJoin = g.lineCap = 'round'; if (kind === 'phone') { box(x - 15, y - 27, 30, 54, 6); g.stroke(); for (const [a, b] of [[-7, -12], [2, -12], [-7, -3]]) g.fillRect(x + a, y + b, 6, 6); g.fillRect(x + 3, y - 1, 3, 3); g.fillRect(x - 4, y + 17, 8, 3); } else { box(x - 24, y - 21, 48, 32, 4); g.stroke(); g.beginPath(); g.moveTo(x - 32, y + 20); g.lineTo(x + 32, y + 20); g.stroke(); } }
  const WAYS = [['phone', 'With your phone', 'Scan a QR code'], ['usb', 'With a computer', 'USB-C cable and a web page']];
  function spinner(phase, cy) { const a = phase * 5; g.lineWidth = 8; g.lineCap = 'round'; g.strokeStyle = INK; g.globalAlpha = .18; g.beginPath(); g.arc(W / 2, cy * W, 34, 0, 7); g.stroke(); g.globalAlpha = 1; g.beginPath(); g.arc(W / 2, cy * W, 34, a, a + 1.4); g.stroke(); }
  /* v: view {name, url, left, total, boot:[pct,label], now, link, bl} */
  function draw(v) {
    g.globalAlpha = 1;
    if (!v || v.bl <= 0 || v.name === 'off') { g.fillStyle = '#050506'; g.fillRect(0, 0, W, W); return cv; }
    g.fillStyle = BG; g.fillRect(0, 0, W, W);
    switch (v.name) {
      case 'boot': txt('Maratus', .43, 64, { bold: 1 }); { const w = 320 * W / 720, h = 8 * W / 720, x = (W - w) / 2, y = .56 * W; g.globalAlpha = .2; g.fillStyle = INK; g.fillRect(x, y, w, h); g.globalAlpha = 1; g.fillRect(x, y, w * v.boot[0] / 100, h); } txt(v.boot[1], .62, 20, { a: .75 }); break;
      case 'idle': case 'offline': { const d = v.now; txt(d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }), .585, 64, { bold: 1 }); txt(d.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' }), .672, 33 * .85, { a: .6 }); bars(v.flash != null ? v.flash : v.name === 'offline' ? 0 : 4); break; }
      case 'qr': case 'pinned': txt('Scan QR', .105, 36, { bold: 1 }); drawQR(v.url, .22, .19, .56);
        if (v.name === 'qr') { const s = Math.max(0, Math.ceil(v.left)); txt('Expires in', .815, 18, { a: .7 }); txt(Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'), .862, 34, { bold: 1 }); g.globalAlpha = .2; g.fillStyle = INK; g.fillRect(.22 * W, .915 * W, .56 * W, 5); g.globalAlpha = 1; g.fillRect(.22 * W, .915 * W, .56 * W * Math.max(0, v.left / v.total), 5); } break;
      case 'processing': { const a = v.phase * 5; g.lineWidth = 8; g.lineCap = 'round'; g.strokeStyle = INK; g.globalAlpha = .18; g.beginPath(); g.arc(W / 2, .42 * W, 34, 0, 7); g.stroke(); g.globalAlpha = 1; g.beginPath(); g.arc(W / 2, .42 * W, 34, a, a + 1.4); g.stroke(); txt('Getting things ready…', .58, 26, { bold: 1 }); txt('This only takes a moment', .67, 16, { a: .7 }); break; }
      case 'sent': icon('ok', .38); txt("You're all set", .54, 26, { bold: 1 }); txt('Check your phone — all set. Thank you!', .61, 16); txt('Returning to start…', .70, 14, { a: .6 }); break;
      case 'error': icon('net', .36); txt('Something went wrong', .54, 24, { bold: 1 }); txt('The device is offline right now.', .61, 16); txt('Please ask a team member for help', .68, 15, { a: .7 }); break;
      case 'paused': icon('pause', .38); txt('Currently unavailable', .54, 24, { bold: 1 }); txt('This screen is paused right now.', .61, 16, { a: .75 }); break;
      case 'choose': txt('Set up Wi-Fi', .115, 40, { bold: 1 });
        WAYS.forEach(([k, a, b], i) => { const on = v.pick === i, y = 100 + i * 128, c = on ? BG : INK; col(INK); box(42, y, 396, 112, 16); if (on) g.fill(); else { g.lineWidth = 2.5; g.globalAlpha = .45; g.stroke(); g.globalAlpha = 1; } gear(k, 92, y + 56, c); line(a, 140, y + 41, 27, c, 1); line(b, 140, y + 74, 18, c); });
        if (v.hold > 0) { col(INK); g.globalAlpha = .2; box(42, 381, 396, 18, 9); g.fill(); g.globalAlpha = 1; if (v.hold > .04) { box(42, 381, Math.max(18, 396 * v.hold), 18, 9); g.fill(); } txt('Keep holding', .89, 27, { bold: 1 }); }
        else { txt('Press the key to switch', .815, 27); txt('Hold it to choose', .875, 27); } break;
      case 'phone': if (v.step) { icon(v.err ? 'bad' : 'ok', .3); txt(v.err ? 'Wrong password' : 'Phone connected', .47, 36, { bold: 1 }); txt(v.err ? 'Try again on your phone' : 'Choose your Wi-Fi on your phone', .56, 25); } else { txt('Scan to connect', .095, 36, { bold: 1 }); drawQR(v.url, .2, .17, .6); txt('Then choose your Wi-Fi on your phone', .835, 25); } txt('Press the key to go back', .925, 21, { a: .7 }); break;
      case 'usb': if (v.step) { icon(v.err ? 'bad' : 'ok', .3); txt(v.err ? 'Wrong password' : 'Computer connected', .47, 36, { bold: 1 }); txt(v.err ? 'Try again on the web page' : 'Choose your Wi-Fi on the web page', .56, 25); } else { txt('Set up with a computer', .13, 36, { bold: 1 }); [['1', 'Plug a USB-C cable into me'], ['2', 'Open maratus.co/setup'], ['3', 'Press Connect on the page']].forEach(([n, t], i) => { const y = 140 + i * 78; col(INK); g.beginPath(); g.arc(76, y, 21, 0, 7); g.fill(); g.font = '700 22px "Device", sans-serif'; g.textAlign = 'center'; g.fillStyle = BG; g.fillText(n, 76, y + 1); line(t, 116, y, 23, INK, 1); }); txt('Use Chrome or Edge', .755, 25); } txt('Press the key to go back', .925, 21, { a: .7 }); break;
      case 'joining': spinner(v.phase, .38); txt('Connecting to', .55, 27); txt(v.ssid, .62, 36, { bold: 1 }); break;
      case 'done': icon('ok', .38); txt('Wi-Fi connected', .55, 38, { bold: 1 }); txt('This device is ready', .63, 26); break;
      case 'setup': txt("Let's pair this device", .18, 24, { bold: 1 }); txt('Claim it from your admin dashboard to start.', .25, 15, { a: .75 });
        ['1.  Open your Maratus dashboard', '2.  Add a screen to a store', '3.  Enter the code below'].forEach((s, i) => txt(s, .39 + i * .07, 17, { align: 'left', x: .24 })); txt('ABCD-2345', .72, 40, { bold: 1, x: .4 }); drawQR('https://maratus.co', .64, .63, .2); txt('SN 0000-SIM', .95, 14, { a: .6 }); break;
    }
    if (v.hot) { g.fillStyle = INK; g.fillRect(0, 446, W, 34); g.font = '700 19px "Device", sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = BG; g.fillText('Too warm, cooling down', W / 2, 464); }
    if (v.bl < 1) { g.fillStyle = 'rgba(5,5,6,' + (1 - v.bl) + ')'; g.fillRect(0, 0, W, W); }
    return cv;
  }
  return { draw, canvas: cv, W };
})();
