"""Settings by hand: every control once, the light's current, the guard, the matrix buttons, the keyboard."""
import pathlib
from playwright.sync_api import sync_playwright
H = pathlib.Path(__file__).parent
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/chromium'); g = b.new_page(viewport=dict(width=1200, height=900), reduced_motion='reduce'); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
    g.goto((H/'site/index.html').as_uri()+'#kontroller'); g.wait_for_timeout(1000); st = lambda: g.evaluate("[SIM.S.name, SIM.C.power, SIM.C.net, SIM.sol && +SIM.sol.pk.core.toFixed(2), SIM.sol && +SIM.sol.a.leds.toFixed(2), SIM.T && +(SIM.C.room+SIM.T.mid.p4).toFixed(0)].join(' ')")
    g.evaluate("SIM.run('pin')"); g.wait_for_timeout(300); print('start', st())
    for k, v in (('net', 'eth'), ('power', 'usb3'), ('power', 'dock18'), ('light', 'white'), ('light', 'off'), ('audio', 'tone'), ('load', True), ('room', 40), ('worst', True), ('fault', 'wire'), ('fault', 'short'), ('light', 'one'), ('power', 'none'), ('power', 'both'), ('net', 'none'), ('net', 'wifi')):
        g.evaluate(f"SIM.set('{k}', {str(v).lower() if isinstance(v, bool) else repr(v)})"); g.wait_for_timeout(250); print(k, v, '->', st())
    g.evaluate("location.hash='durumlar'"); g.wait_for_timeout(200); n = g.locator('#mx tbody button').count(); print('matrix', n)
    for i in range(0, n, 7): g.evaluate("location.hash='durumlar'"); g.wait_for_timeout(120); g.locator('#mx tbody button').nth(i).click(); g.wait_for_timeout(120); print('  ', i, g.evaluate('location.hash'), st())
    g.evaluate("(SIM.run('full'), location.hash='isi')"); g.wait_for_timeout(300); g.locator('#guard').check(); g.wait_for_timeout(300); g.screenshot(path='img/s-guard.png'); g.evaluate("location.hash='dalga'"); g.wait_for_timeout(200)
    for w in g.evaluate("[...document.querySelectorAll('#wlist button')].map(b=>b.dataset.id)"): g.evaluate(f"SIM.wave('{w}')"); print(w, g.evaluate("[document.querySelectorAll('#wc svg').length, /NaN|undefined/.test(document.querySelector('#wc').innerHTML)].join()"))
    g.evaluate("location.hash='kartlar'"); print('NaN on boards', g.evaluate("/NaN|undefined/.test(document.querySelector('#s-kartlar').innerHTML.replace(/data:[^\"]*/g,''))")); print('small text', g.evaluate("[...new Set([...document.querySelectorAll('body *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType==3&&n.data.trim())&&parseFloat(getComputedStyle(e).fontSize)<13&&!['SCRIPT','STYLE','TITLE'].includes(e.tagName)).map(e=>e.tagName+'.'+e.className))].join()")); print('errors', errs); b.close()
