"""Runs every ready-made situation, checks the screen's QR with a decoder and collects page errors."""
import pathlib
from playwright.sync_api import sync_playwright
H = pathlib.Path(__file__).parent
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/chromium'); g = b.new_page(viewport=dict(width=1200, height=900)); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
    g.goto((H/'site/index.html').as_uri()+'#kontroller'); g.wait_for_timeout(1200); g.add_script_tag(content=(H/'lib/jsqr.js').read_text())
    read = """() => { const c = document.querySelector('#flat'), d = c.getContext('2d').getImageData(0, 0, 480, 480), q = jsQR(d.data, 480, 480); return { st: SIM.S.name, power: SIM.C.power, docked: SIM.C.docked, qr: q && q.data, v: document.querySelector('#verdict').innerText.replace(/\\n/g, ' | '), log: [...document.querySelectorAll('#log li span')].slice(0, 4).map(x => x.textContent) } }"""
    ids = g.evaluate("[...document.querySelectorAll('#presets button')].map(b => b.dataset.id)")
    for i in ids:
        g.evaluate("document.querySelector('#log').replaceChildren()"); g.evaluate(f"SIM.run('{i}')"); g.wait_for_timeout({'boot': 6500, 'ota': 14500, 'hot': 3200, 'wake': 3000}.get(i, 2300)); r = g.evaluate(read); print(i, '->', r['st'], r['power'], 'docked' if r['docked'] else 'alone', '| QR', r['qr'], '|', r['v'][:150]); [print('      ', x[:170]) for x in r['log']]
    print('errors', errs); b.close()
