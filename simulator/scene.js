/* The device in 3D: the project's own CAD (mechanical/dock-lens-tile), millimetres, z up. */
const Scene = (() => {
  const T = THREE, S = { ok: false };
  const TILT = 25 * Math.PI / 180, N = new T.Vector3(0, -Math.sin(TILT), Math.cos(TILT)), DOWN = new T.Vector3(0, -Math.cos(TILT), -Math.sin(TILT));
  const TL = new T.Vector3(-35.93, 75.4402, 60.2255);                          // the lit area's top left corner; PCB (1.07, -8.663)
  const pcb = (x, y, n) => TL.clone().addScaledVector(N, n - 22.70).add(new T.Vector3(x - 1.07, 0, 0)).addScaledVector(DOWN, y + 8.663);
  let ren, scene, cam, root, dock, core, parts = {}, scrTex, ringCol, halo, lamps = [], hemi, sun, ground, usb, k = { alone: 0, open: 0, dark: 0 }, goal = { alone: 0, open: 0, dark: 0 };
  let az = -.5, el = .5, zoom = 1, el0 = 0, box, dirty = true;
  const mix = (a, b, t) => a + (b - a) * t, ease = t => t * t * (3 - 2 * t);
  function geom(meta, buf, name) {
    const p = meta.parts[name], pad = n => n + (-n & 3), g = new T.BufferGeometry(); let o = p.o;
    const q = new Uint16Array(buf, o, p.v * 3); o += pad(p.v * 6); const m = new Int8Array(buf, o, p.v * 3); o += pad(p.v * 3);
    const pos = new Float32Array(p.v * 3), nor = new Float32Array(p.v * 3); for (let i = 0; i < p.v * 3; i++) { const a = i % 3; pos[i] = meta.lo[a] + q[i] / 65535 * (meta.hi[a] - meta.lo[a]); nor[i] = m[i] / 127; }
    g.setAttribute('position', new T.BufferAttribute(pos, 3)); g.setAttribute('normal', new T.BufferAttribute(nor, 3)); g.setIndex(new T.BufferAttribute(p.w ? new Uint32Array(buf, o, p.i) : new Uint16Array(buf, o, p.i), 1)); return g;
  }
  function env() { const s = new T.Scene(), b = new T.BoxGeometry(1, 1, 1), add = (c, p, d) => { const m = new T.Mesh(b, new T.MeshBasicMaterial({ color: c })); m.position.set(...p); m.scale.set(...d); s.add(m); };
    const room = new T.Mesh(b, new T.MeshBasicMaterial({ color: 0x8d9096, side: T.BackSide })); room.scale.set(20, 12, 20); s.add(room); add(0xffffff, [0, 5.8, 0], [9, .1, 5]); add(0xffffff, [-9.8, 1, 2], [.1, 6, 6]); add(0xd9dde4, [9.8, 2, -3], [.1, 4, 8]); add(0x2c2e33, [0, -5.9, 0], [20, .1, 20]);
    const pm = new T.PMREMGenerator(ren), t = pm.fromScene(s, .03).texture; pm.dispose(); return t; }
  function init(el, meta, buf, boardImg, screenCanvas) {
    box = el; try { ren = new T.WebGLRenderer({ antialias: true, alpha: true }); } catch (e) { return false; }
    ren.setPixelRatio(Math.min(2, devicePixelRatio || 1)); ren.outputEncoding = T.sRGBEncoding; ren.toneMapping = T.ACESFilmicToneMapping; ren.toneMappingExposure = 1.05; ren.shadowMap.enabled = true; ren.shadowMap.type = T.PCFSoftShadowMap; el.appendChild(ren.domElement);
    scene = new T.Scene(); scene.environment = env(); cam = new T.PerspectiveCamera(26, 1, 10, 3000);
    hemi = new T.HemisphereLight(0xffffff, 0x9a9da3, .35); scene.add(hemi); sun = new T.DirectionalLight(0xffffff, 1.5); sun.position.set(-140, 260, 120); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 7; sun.shadow.bias = -.0006; Object.assign(sun.shadow.camera, { left: -190, right: 190, top: 190, bottom: -190, near: 20, far: 700 }); scene.add(sun);
    ground = new T.Mesh(new T.PlaneGeometry(2400, 2400), new T.ShadowMaterial({ opacity: .22 })); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
    root = new T.Group(); root.rotation.x = -Math.PI / 2; scene.add(root); dock = new T.Group(); core = new T.Group(); root.add(dock, core);
    const std = (c, r, o = {}) => new T.MeshStandardMaterial(Object.assign({ color: new T.Color(c).convertSRGBToLinear(), roughness: r, metalness: 0 }, o));
    const black = std(0x232326, .5), M = { shell: std(0x232326, .5, { transparent: true }), plate: std(0xff5a12, .42), 'light-ring': new T.MeshStandardMaterial({ color: 0xffffff, roughness: .35, vertexColors: true, emissive: 0x000000 }), 'core-body': black, 'core-key': black, 'core-lens': std(0x050506, .06), 'core-panel': std(0x0a0a0c, .3), 'base-board': std(0x1f6b45, .55), 'dock-contact': std(0x1f6b45, .55), 'led-strip': std(0xf2f2ee, .6), 'cable-usb': std(0x3b3c41, .6), 'lan-plug': black, 'usb-lock': black, 'lock-screw': std(0xb9bbc0, .3, { metalness: .8 }), 'core-magnets': std(0xc4c6ca, .25, { metalness: .9 }), 'dock-magnets': std(0xc4c6ca, .25, { metalness: .9 }) };
    for (const n in meta.parts) { const m = new T.Mesh(geom(meta, buf, n), M[n]); m.castShadow = n !== 'light-ring'; m.receiveShadow = n !== 'light-ring'; parts[n] = m; (n.startsWith('core') ? core : dock).add(m); }
    // ring colours
    const rg = parts['light-ring'].geometry, np = rg.attributes.position.count; ringCol = new T.BufferAttribute(new Float32Array(np * 3).fill(.72), 3); rg.setAttribute('color', ringCol);
    const c = centre(7), ang = new Float32Array(np), P = rg.attributes.position, d = new T.Vector3(); for (let i = 0; i < np; i++) { d.fromBufferAttribute(P, i).sub(c); ang[i] = Math.atan2(-d.dot(DOWN), d.x); } S.ang = ang;
    // glow round the ring: a flat band in the ring's plane that fades outwards
    const n = 160, hp = [], hi = [], ha = []; const R = 43.3, rr = 12; const out = t => { const cx = Math.cos(t), sy = Math.sin(t), q = R - rr, sgn = v => v < 0 ? -1 : 1; let lo = 0, hi = 90; for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2, x = Math.max(0, Math.abs(cx * m) - q), y = Math.max(0, Math.abs(sy * m) - q); (Math.abs(cx * m) <= R && Math.abs(sy * m) <= R && Math.hypot(x, y) <= rr) ? lo = m : hi = m; } return lo; };
    for (let i = 0; i <= n; i++) { const t = i / n * 2 * Math.PI, r = out(t); for (const [k, a] of [[-1.5, .5], [2, .42], [8, .13], [20, 0]]) { const p = c.clone().add(new T.Vector3(Math.cos(t) * (r + k), 0, 0)).addScaledVector(DOWN, -Math.sin(t) * (r + k)); hp.push(p.x, p.y, p.z); ha.push(a, t); } if (i < n) for (let j = 0; j < 3; j++) { const b = i * 4 + j; hi.push(b, b + 1, b + 4, b + 1, b + 5, b + 4); } }
    const hg = new T.BufferGeometry(); hg.setAttribute('position', new T.Float32BufferAttribute(hp, 3)); hg.setAttribute('color', new T.BufferAttribute(new Float32Array(hp.length / 3 * 4), 4)); hg.setIndex(hi); halo = new T.Mesh(hg, new T.MeshBasicMaterial({ vertexColors: true, transparent: true, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide, toneMapped: false })); halo.userData.a = ha; dock.add(halo);
    for (let i = 0; i < 6; i++) { const l = new T.PointLight(0xffffff, 0, 90, 2), t = (i + .5) / 6 * 2 * Math.PI; l.position.copy(c.clone().add(new T.Vector3(Math.cos(t) * 66, 0, 0)).addScaledVector(DOWN, -Math.sin(t) * 66).addScaledVector(N, -3)); l.userData.t = t; dock.add(l); lamps.push(l); }
    // the panel's picture and the Core's board
    scrTex = new T.CanvasTexture(screenCanvas); scrTex.encoding = T.sRGBEncoding; scrTex.anisotropy = ren.capabilities.getMaxAnisotropy();
    parts.screen = quad(1.07, -8.663, 71.86, 70.18, 22.75, new T.MeshBasicMaterial({ map: scrTex, toneMapped: false })); core.add(parts.screen);
    const bt = new T.Texture(boardImg); bt.encoding = T.sRGBEncoding; bt.anisotropy = 8; bt.needsUpdate = true;
    parts.pcb = quad(0, 0, 74, 73.99, 14.87, new T.MeshStandardMaterial({ map: bt, transparent: true, roughness: .5, side: T.DoubleSide })); core.add(parts.pcb);
    const sl = new T.Mesh(new T.BoxGeometry(73.6, 72.8, 1.1), std(0x17181b, .6)); sl.position.copy(pcb(37, 36.6, 14.25)); sl.rotation.x = TILT; core.add(sl); parts.slab = sl;
    // the Core's own USB-C cable
    const a = pcb(37, 77, 13.2), pts = [a, a.clone().addScaledVector(DOWN, 14), a.clone().addScaledVector(DOWN, 34).add(new T.Vector3(3, 0, -2)), a.clone().addScaledVector(DOWN, 80).add(new T.Vector3(26, 0, -3)), a.clone().addScaledVector(DOWN, 130).add(new T.Vector3(40, 0, -3))];
    usb = new T.Group(); const tube = new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts), 60, 1.9, 12), std(0x3b3c41, .6)); const plug = new T.Mesh(new T.BoxGeometry(12, 20, 6.4), std(0x2b2c30, .5)); plug.position.copy(a.clone().addScaledVector(DOWN, 9)); plug.rotation.x = TILT; tube.castShadow = plug.castShadow = true; usb.add(tube, plug); core.add(usb);
    control(ren.domElement); new ResizeObserver(size).observe(el); size(); S.ok = true; return true;
  }
  const centre = n => pcb(37, -8.663 + 35.09 + 2.27, n);
  function quad(x, y, w, h, n, mat) { const g = new T.BufferGeometry(), p = [pcb(x, y, n), pcb(x + w, y, n), pcb(x + w, y + h, n), pcb(x, y + h, n)]; g.setAttribute('position', new T.Float32BufferAttribute(p.flatMap(v => [v.x, v.y, v.z]), 3)); g.setAttribute('normal', new T.Float32BufferAttribute([0, 1, 2, 3].flatMap(() => [N.x, N.y, N.z]), 3)); g.setAttribute('uv', new T.Float32BufferAttribute([0, 1, 1, 1, 1, 0, 0, 0], 2)); g.setIndex([0, 3, 2, 0, 2, 1]); return new T.Mesh(g, mat); }
  function size() { const w = box.clientWidth, h = box.clientHeight; if (!w || !h) return; ren.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); }
  function control(c) { let p = null; const pts = new Map(); let pinch = 0; c.style.touchAction = 'pan-y'; c.addEventListener('pointerdown', e => { pts.set(e.pointerId, e); p = [e.clientX, e.clientY]; try { c.setPointerCapture(e.pointerId); } catch (x) { /* synthetic pointer */ } });
    c.addEventListener('pointermove', e => { if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, e); if (pts.size === 2) { const [a, b] = [...pts.values()], d = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY); if (pinch) S.zoom(pinch / d); pinch = d; return; } az -= (e.clientX - p[0]) * .008; el = Math.max(-.05, Math.min(1.5, el + (e.clientY - p[1]) * .006)); p = [e.clientX, e.clientY]; });
    const end = e => { pts.delete(e.pointerId); pinch = 0; }; c.addEventListener('pointerup', end); c.addEventListener('pointercancel', end); c.addEventListener('wheel', e => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); S.zoom(Math.exp(e.deltaY * .002)); }, { passive: false }); }
  S.zoom = f => { zoom = Math.max(.4, Math.min(2, zoom * f)); };
  S.turn = (a, b) => { az += a; el = Math.max(-.05, Math.min(1.5, el + b)); };
  S.view = v => { [az, el, zoom] = { front: [-.5, .5, 1], screen: [0, goal.alone > .5 ? 1.5 : 1.13, .62], back: [2.7, .42, 1.05], top: [-.35, 1.2, 1] }[v]; };
  S.alone = b => { if (goal.alone !== +b) { goal.alone = +b; el = b ? .95 : .5; } }; S.open = b => { goal.open = +b; }; S.dark = b => { goal.dark = +b; };
  S.snap = () => { k = Object.assign({}, goal); };
  const col = new T.Color();
  function ringColour(mode, hex, t, a, out) { if (mode === 'rainbow') { let h = (a / (2 * Math.PI) + t * .06) % 1; if (h < 0) h += 1; out.setHSL(h, 1, .5); } else if (mode === 'one') out.set(hex); else out.setRGB(1, .97, .92); return out; }
  /* s: {light: off|one|rainbow|white, hex, screenOn, cable, usb} */
  S.frame = (dt, t, s) => {
    if (!S.ok) return; const sp = 1 - Math.exp(-dt * 5); for (const q in k) { k[q] = mix(k[q], goal[q], sp); if (Math.abs(k[q] - goal[q]) < .002) k[q] = goal[q]; }
    const al = ease(k.alone), op = ease(k.open), dk = k.dark, lit = s.light !== 'off';
    const c0 = pcb(37, 36.6, 15), tgt = new T.Vector3(mix(c0.x, -8, al), mix(c0.y, 40, al), mix(c0.z, 6.93, al) + Math.sin(Math.PI * al) * 45), R = new T.Matrix4().makeRotationX(-TILT * al);
    core.rotation.x = -TILT * al; core.position.copy(tgt.sub(c0.clone().applyMatrix4(R))); dock.position.set(118 * al, 22 * al, 0);
    const lift = (m, d) => m.position.copy(N).multiplyScalar(d * op); ['core-body', 'core-key', 'core-magnets'].forEach(n => lift(parts[n], 26)); lift(parts.pcb, 52); parts.slab.position.copy(pcb(37, 36.6, 14.25)).addScaledVector(N, 52 * op); ['core-lens', 'core-panel', 'screen'].forEach(n => lift(parts[n], 88)); lift(usb, 52);
    parts.shell.material.opacity = mix(1, .16, op); parts.shell.material.depthWrite = op < .3; parts.shell.castShadow = op < .5;
    parts['cable-usb'].visible = s.cable; usb.visible = s.usb;
    const br = lit ? 1 : 0;
    for (let i = 0; i < S.ang.length; i++) { if (lit) { ringColour(s.light, s.hex, t, S.ang[i], col).convertSRGBToLinear(); ringCol.setXYZ(i, col.r * 1.5 + .12, col.g * 1.5 + .12, col.b * 1.5 + .12); } else ringCol.setXYZ(i, .5, .51, .53); } ringCol.needsUpdate = true;
    if (!S.basic) { S.basic = new T.MeshBasicMaterial({ vertexColors: true, toneMapped: false }); S.std = parts['light-ring'].material; } parts['light-ring'].material = lit ? S.basic : S.std;
    const hc = halo.geometry.attributes.color, ha = halo.userData.a; halo.visible = lit; if (lit) { for (let i = 0; i < ha.length / 2; i++) { ringColour(s.light, s.hex, t, ha[i * 2 + 1], col); hc.setXYZW(i, col.r, col.g, col.b, ha[i * 2] * mix(.45, 1, dk) * (1 - .6 * op)); } hc.needsUpdate = true; }
    lamps.forEach(l => { l.intensity = br * mix(.35, 1.5, dk); if (lit) ringColour(s.light, s.hex, t, l.userData.t, l.color); });
    hemi.intensity = mix(.35, .05, dk); sun.intensity = mix(1.5, .06, dk); parts.screen.material.color.setScalar(1); S.envK = mix(1, .12, dk); scene.traverse(o => { if (o.material && 'envMapIntensity' in o.material) o.material.envMapIntensity = S.envK; }); ground.material.opacity = mix(.22, .1, dk);
    if (s.screenDirty) scrTex.needsUpdate = true;
    const look = new T.Vector3(mix(0, 34, al), mix(mix(26, 8, al), 62, op), mix(-46, -46, al)), nar = cam.aspect < 1 ? 1.12 / Math.max(.6, cam.aspect) : 1, dist = mix(mix(330, 440, al), 560, op) * zoom * nar;
    if (goal.alone && zoom < .8) look.x = mix(look.x, -8, 1); cam.position.set(look.x + dist * Math.cos(el) * Math.sin(az), look.y + dist * Math.sin(el), look.z + dist * Math.cos(el) * Math.cos(az)); cam.lookAt(look); ren.render(scene, cam);
  };
  S.init = init; return S;
})();
