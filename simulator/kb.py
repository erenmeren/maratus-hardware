import pathlib
from playwright.sync_api import sync_playwright
H = pathlib.Path(__file__).parent
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--disable-gpu', '--disable-3d-apis']); g = b.new_page(viewport=dict(width=390, height=844), has_touch=True, is_mobile=True); g.goto((H/'site/index.html').as_uri()+'#device'); g.wait_for_timeout(1000); st = lambda: g.evaluate("SIM.S.name+' '+SIM.S.pick")
    g.evaluate("SIM.run('pair')"); g.wait_for_timeout(400); g.locator('#key').focus(); g.keyboard.press(' ', delay=100); g.wait_for_timeout(200); print('space short', st()); g.keyboard.down('Enter'); g.wait_for_timeout(2100); g.keyboard.up('Enter'); g.wait_for_timeout(200); print('enter held', st())
    g.evaluate("SIM.run('pair')"); g.wait_for_timeout(300); g.locator('#key').tap(); g.wait_for_timeout(200); print('tap', st()); g.locator('#key').scroll_into_view_if_needed(); g.screenshot(path='img/s-setup-m.png'); print('overflow', g.evaluate('document.documentElement.scrollWidth-innerWidth')); b.close()
