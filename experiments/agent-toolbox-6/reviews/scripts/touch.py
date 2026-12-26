import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, time, io, math, shutil, numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
B = 'file:///G:/strehl-work/tb-wild2/bundle/'; O = 'G:/strehl-work/tb-review-wild2/pages/'
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
prof = rf'G:\strehl-work\tb-review-wild2\prof-{os.getpid()}'
with sync_playwright() as pw:
    c = pw.chromium.launch_persistent_context(prof, executable_path=EDGE, headless=False, args=['--headless=new', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-first-run'], viewport=dict(width=390, height=844), device_scale_factor=1, offline=True)
    def shot(p): return np.asarray(Image.open(io.BytesIO(p.screenshot(timeout=90000))).convert('RGB')).astype(int)
    d = lambda a, b: np.abs(a - b)[:760].max(2)
    for n in ('11-only-while-it-moves', '11-only-while-it-moves-second'):
        p = c.new_page(); p.goto(B + n + '.html'); time.sleep(9)
        S = [shot(p) for _ in range(5)]; m = np.maximum.reduce([d(S[i], S[i + 1]) for i in range(4)])
        Image.fromarray(np.clip(m, 0, 255).astype(np.uint8)).save(O + n + '-moved.png'); Image.fromarray(S[2].astype(np.uint8)).save(O + n + '-frozen.png')
        p.mouse.move(200, 400); p.mouse.down(); time.sleep(1.5); a = shot(p); time.sleep(.7); b = shot(p)
        print(n, 'walking: pixels changed %.3f' % (m > 20).mean(), 'touched: %.4f' % (d(a, b) > 20).mean(), 'hint opacity after touch', p.evaluate("getComputedStyle(document.getElementById('do')).opacity")); p.mouse.up(); p.close()
    p = c.new_page(); p.goto(B + '08-unstirred.html'); time.sleep(2); a = shot(p)
    def turn(k, s=60):
        for i in range(s + 1):
            t = k * 2 * math.pi * i / s; p.mouse.move(195 + 90 * math.cos(t), 420 + 90 * math.sin(t))
    p.mouse.move(285, 420); p.mouse.down(); turn(1.5); time.sleep(.6); m = shot(p); turn(-1.5) if False else None
    for i in range(61):
        t = 1.5 * 2 * math.pi * (1 - i / 60); p.mouse.move(195 + 90 * math.cos(t), 420 + 90 * math.sin(t))
    p.mouse.up(); time.sleep(1.5); z = shot(p); print('08 stirred mean change %.1f; turned back %.2f, largest %d' % (np.abs(m - a)[:760].mean(), np.abs(z - a)[:760].mean(), np.abs(z - a)[:760].max()))
    Image.fromarray(np.hstack([a, m, z]).astype(np.uint8)).save(O + '08-touch.png'); p.close()
    p = c.new_page(); p.goto(B + '05-any-crumb-of-it.html'); time.sleep(3); p.mouse.click(200, 700); time.sleep(5); a = shot(p); p.mouse.move(120, 250); p.mouse.down(); time.sleep(3); b = shot(p); p.mouse.up()
    Image.fromarray(np.hstack([a, b]).astype(np.uint8)).save(O + '05-touch.png'); p.close()
    p = c.new_page(); p.goto(B + '02-it-has-eyes-again.html'); time.sleep(2); p.mouse.move(150, 350); time.sleep(2.5); a = shot(p); p.mouse.move(330, 500); time.sleep(2.5); b = shot(p)
    Image.fromarray(np.hstack([a, b]).astype(np.uint8)).save(O + '02-touch.png'); c.close()
shutil.rmtree(prof, ignore_errors=True)
