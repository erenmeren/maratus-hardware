"""The hot-room rule on the page: slider up, light off and screen down, slider back, both back; the ready-made situation; the light in the 3D view."""
import pathlib
from playwright.sync_api import sync_playwright
H = pathlib.Path(__file__).parent; bad = []
def ok(c, t): print('PASS' if c else 'FAIL', t); (c or bad.append(t))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--disable-gpu', '--disable-3d-apis']); g = b.new_page(viewport=dict(width=1280, height=960)); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
    g.goto((H/'site/index.html').as_uri()); g.wait_for_function("document.querySelector('#log li span')"); g.wait_for_timeout(500); st = lambda: g.evaluate("({hot:SIM.S.hot,bl:+SIM.S.bl.toFixed(2),leds:SIM.sol.a.leds,p4:Math.round(SIM.C.room+SIM.T.mid.p4),v:document.querySelector('#verdict').innerText,log:(document.querySelector('#log li span')||{}).textContent})")
    g.evaluate("SIM.run('mqtt')"); g.wait_for_timeout(3000); s = st(); ok(not s['hot'] and s['bl'] == 1 and s['leds'] > .8, f'25 C: light on, screen full, P4 {s["p4"]}')
    trace = []
    for r in list(range(25, 56, 1))+list(range(55, 9, -1)):
        g.evaluate(f"(()=>{{const e=document.querySelector('#room');e.value={r};e.dispatchEvent(new Event('input',{{bubbles:true}}));e.dispatchEvent(new Event('change',{{bubbles:true}}))}})()"); trace.append((r, st()['hot']))
    ch = [(a[0], b_[0], b_[1]) for a, b_ in zip(trace, trace[1:]) if a[1] != b_[1]]; ok(len(ch) == 2 and ch[0][2] and not ch[1][2] and ch[0][1] > ch[1][1] and ch[0][1] > 38, f'one change up, one down: {ch}')
    for pw in ('usb3',): g.evaluate(f"SIM.set('power','{pw}')"); g.wait_for_timeout(6500); g.evaluate("SIM.set('room',50)"); g.wait_for_timeout(300); s = st(); ok(not s['hot'], f'Core alone at 50 C stays at full brightness, P4 {s["p4"]}')
    g.evaluate("SIM.set('room',25)"); g.evaluate("SIM.run('room50')"); g.wait_for_timeout(2500); s = st(); ok(s['hot'] and s['bl'] == .4 and s['leds'] == .07 and s['p4'] < 90, f'ready-made: hot, screen {s["bl"]}, P4 {s["p4"]}, "{s["v"][:120]}"'); g.screenshot(path=str(H/'img/hot-1.png'))
    g.add_script_tag(content=(H/'lib/jsqr.js').read_text()); g.evaluate("(SIM.run('mqtt'), SIM.set('room',50))"); g.wait_for_timeout(3500); q = g.evaluate("(()=>{const d=document.querySelector('#flat').getContext('2d').getImageData(0,0,480,480),q=jsQR(d.data,480,480);return [SIM.S.name,SIM.S.bl,q&&q.data]})()"); ok(q[0] == 'qr' and abs(q[1]-.4) < .01 and q[2], f'the QR reads on the dimmed screen: {q}'); g.evaluate("SIM.set('room',25)"); g.evaluate("SIM.run('room50')"); g.wait_for_timeout(2500)
    g.wait_for_timeout(5500); s = st(); ok(not s['hot'] and s['bl'] == 1 and s['leds'] > .8, f'and back: {s["log"]}'); g.screenshot(path=str(H/'img/hot-2.png'))
    g.evaluate("(SIM.run('full'), location.hash='heat')"); g.wait_for_timeout(500); g.locator('#guard').check(); g.wait_for_timeout(400); g.screenshot(path=str(H/'img/hot-3.png'), full_page=True); print(g.inner_text('#hwhen'))
    g.evaluate("(SIM.run('mqtt'), location.hash='boards')"); g.wait_for_timeout(300); g.locator('#bsel button').nth(2).click(); g.wait_for_timeout(500); g.screenshot(path=str(H/'img/hot-4.png'), full_page=True)
    g.set_viewport_size(dict(width=390, height=844)); g.evaluate("location.hash='heat'"); g.wait_for_timeout(300); ok(g.evaluate("document.documentElement.scrollWidth<=390"), 'no overflow on a phone'); g.screenshot(path=str(H/'img/hot-5.png'), full_page=True)
    ok(not errs, f'page errors {errs}'); b.close(); print('FAILED' if bad else 'ALL PASS', len(bad))
