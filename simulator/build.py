#!/usr/bin/env python3
"""Puts the simulator into one file, site/index.html. The parts: index.src.html, model.js, power.js, guard.js, charts.js, waves.js, screen.js, scene.js, app.js, data/, lib/."""
import base64, json, pathlib, re
H = pathlib.Path(__file__).resolve().parent; b = lambda p: base64.b64encode(pathlib.Path(p).read_bytes()).decode(); t = lambda p: (H/p).read_text()
copper = {n: dict(json.loads(t(f'data/cu-{n}.json')), png=b(H/f'data/cu-{n}.png')) for n in ('VBUS', 'VIN', '5V_SYS', '3V3', 'PHY_3V3', 'VDD_HP')}
data = dict(heat=json.loads(t('data/heat.json')), parts=json.loads(t('data/parts.json')), waves=json.loads(t('data/waves.json')), mesh=json.loads(t('data/mesh.json')), copper=copper)
code = '{\n' + '\n'.join(t(f) for f in ('model.js', 'power.js', 'guard.js', 'charts.js', 'waves.js', 'screen.js', 'scene.js', 'app.js')).replace('</script', '<\\/script') + '\n}'
R = {'pjs-latin': b(H/'lib/pjs-latin.woff2'), 'pjs-latin-ext': b(H/'lib/pjs-latin-ext.woff2'), 'dev-regular': b(H/'lib/pjs-regular.ttf'), 'dev-bold': b(H/'lib/pjs-bold.ttf'), 'DATA': json.dumps(data, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/'), 'MESH': b(H/'data/mesh.bin'), 'CODE': code, 'FINDINGS': t('findings.html') if (H/'findings.html').exists() else ''}
for n in ('core', 'base', 'contact'): R[n+'.webp'] = b(H/f'data/{n}.webp')
for n in ('three.min.js', 'qrcode.js'): R[n] = t('lib/'+n).replace('</script', '<\\/script')
s = re.sub(r'@@([\w.\-]+)@@', lambda m: R[m[1]], t('index.src.html')); (H/'site').mkdir(exist_ok=True); (H/'site/index.html').write_text(s); print(len(s.encode())/1e6, 'MB')
