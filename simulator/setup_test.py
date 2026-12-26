"""The set-up flow with real presses on the key: both ways, going back, letting go early, waiting, a wrong password, Ethernet, alone and on the Dock."""
import pathlib, base64
from playwright.sync_api import sync_playwright
H = pathlib.Path(__file__).parent; shots = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--disable-gpu', '--disable-3d-apis']); g = b.new_page(viewport=dict(width=1300, height=1300)); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
    g.goto((H/'site/index.html').as_uri()+'#device'); g.wait_for_timeout(1000); g.add_script_tag(content=(H/'lib/jsqr.js').read_text())
    st = lambda: g.evaluate("(()=>{const x=SIM.S.extra||{};return [SIM.S.name,'pick',SIM.S.pick,'step',x.step,'err',x.err,SIM.C.power,SIM.C.net].join(' ')})()")
    qr = lambda: g.evaluate("(()=>{const d=document.querySelector('#flat').getContext('2d').getImageData(0,0,480,480),q=jsQR(d.data,480,480);return q&&q.data})()")
    def shot(n): shots[n] = 1; (H/f'img/set-{n}.png').write_bytes(base64.b64decode(g.evaluate("document.querySelector('#flat').toDataURL().split(',')[1]")))
    ok = lambda n, want, got: print('PASS' if want in str(got) else 'FAIL', n, '|', got)
    def press(ms): x = g.locator('#key').bounding_box(); g.mouse.move(x['x']+50, x['y']+50); g.mouse.down(); g.wait_for_timeout(ms); g.mouse.up(); g.wait_for_timeout(120)
    click = lambda t: (g.locator('#wizp button', has_text=t).click(), g.wait_for_timeout(200))
    g.locator('#presets button', has_text='First set-up').click(); g.wait_for_timeout(300); ok('start', 'choose pick 0', st()); shot('choose0'); g.screenshot(path='img/s-setup.png')
    press(120); ok('short press switches', 'choose pick 1', st()); shot('choose1'); press(120); ok('and back', 'choose pick 0', st()); press(900); ok('let go early', 'choose pick 0', st())
    x = g.locator('#key').bounding_box(); g.mouse.move(x['x']+50, x['y']+50); g.mouse.down(); g.wait_for_timeout(1150); shot('hold'); g.wait_for_timeout(900); ok('hold selects phone', 'phone pick 0 step 0', st()); g.mouse.up(); g.wait_for_timeout(150); ok('release does nothing', 'phone pick 0 step 0', st()); shot('phone0'); ok('QR joins the Core', 'WIFI:T:WPA;S:Maratus-8F3K', qr())
    press(120); ok('short press goes back', 'choose pick 0', st()); press(2200); click('Scan the QR'); ok('phone joined', 'phone pick 0 step 1', st()); shot('phone1'); click('Try a wrong'); g.wait_for_timeout(100); shot('joining'); ok('joining', 'joining', st()); g.wait_for_timeout(2400); ok('wrong password', 'phone pick 0 step 1 err 1', st()); shot('wrong'); click('Connect, right'); g.wait_for_timeout(2500); ok('pairing', 'setup', st()); shot('pair'); click('Enter the code'); ok('done', 'idle', st()); ok('form is back', 'True', g.locator('#msg').is_visible())
    g.locator('#presets button', has_text='First set-up').click(); press(120); press(2200); ok('computer', 'usb pick 1 step 0', st()); shot('usb0'); click('Plug the cable in'); ok('cable on the Dock', 'step 1 err  both', st()); click('Connect and choose'); ok('page talks', 'step 2', st()); shot('usb1'); click('Connect, right'); g.wait_for_timeout(2400); ok('wifi ok', 'done', st()); shot('done'); g.wait_for_timeout(2400); ok('home', 'idle', st())
    g.locator('#presets button', has_text='First set-up').click(); g.evaluate("SIM.set('power','usb3')"); g.wait_for_timeout(2300); ok('alone after power change', 'choose', st()); press(120); press(2200); click('Plug the cable in'); g.wait_for_timeout(2500); ok('alone, computer powers it', 'usb pick 0 step 1 err  usb05', st())
    g.locator('#presets button', has_text='First set-up').click(); g.evaluate("SIM.set('net','eth')"); g.wait_for_timeout(200); ok('Ethernet skips Wi-Fi', 'setup', st())
    g.locator('#presets button', has_text='First set-up').click(); g.wait_for_timeout(300); g.locator('#key').focus(); g.keyboard.press(' ', delay=100); g.wait_for_timeout(150); ok('keyboard', 'choose pick 1', st()); g.wait_for_timeout(25000); ok('nobody presses: nothing is selected', 'choose pick 1', st())
    print('log', g.evaluate("[...document.querySelectorAll('#log li span')].slice(0,2).map(x=>x.textContent)")); g.locator('#presets button', has_text='A message brings').click(); g.wait_for_timeout(2200); ok('message again', 'qr', st()); print('errors', errs); b.close()
