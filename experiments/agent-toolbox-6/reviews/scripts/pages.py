import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, time, json, shutil, numpy as np, io
from PIL import Image
from playwright.sync_api import sync_playwright
B = r'G:\strehl-work\tb-wild2\bundle\\'; O = r'G:\strehl-work\tb-review-wild2\pages'; os.makedirs(O, exist_ok=True)
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
P = ['02-it-has-eyes-again', '05-any-crumb-of-it', '06-one-stroke', '08-unstirred', '11-only-while-it-moves', '05-any-crumb-of-it-second', '11-only-while-it-moves-second']
SPY = """
(()=>{const G=WebGL2RenderingContext.prototype,S={};window.__tex=S;let n=0;const id=new WeakMap();
const bind=G.bindTexture;const cur={};let unit=0;const au=G.activeTexture;G.activeTexture=function(u){unit=u;return au.call(this,u)};
G.bindTexture=function(k,t){cur[unit+'_'+k]=t;if(t&&!id.has(t))id.set(t,++n);return bind.call(this,k,t)};
const note=(g,k,l,f,w,h,d)=>{const t=cur[unit+'_'+k];if(t&&l==0)S[id.get(t)]=[f,w,h,d]};
const a=G.texImage2D;G.texImage2D=function(...v){if(v.length>=9)note(this,v[0],v[1],v[2],v[3],v[4],1);else{const s=v[5];note(this,v[0],v[1],v[2],s.width,s.height,1)}return a.apply(this,v)};
const b=G.texStorage2D;G.texStorage2D=function(...v){note(this,v[0],0,v[2],v[3],v[4],1);return b.apply(this,v)};
const c=G.texStorage3D;G.texStorage3D=function(...v){note(this,v[0],0,v[2],v[3],v[4],v[5]);return c.apply(this,v)};
const e=G.texImage3D;G.texImage3D=function(...v){note(this,v[0],v[1],v[2],v[3],v[4],v[5]);return e.apply(this,v)};
})();"""
BYTES = {0x8058: 4, 0x8C43: 4, 0x881A: 8, 0x8814: 16, 0x822F: 4, 0x8230: 8, 0x822D: 2, 0x822E: 4, 0x8229: 1, 0x822B: 2, 0x8C41: 3, 0x8051: 3, 0x1908: 4, 0x1907: 3, 0x8C3A: 4, 0x881B: 6, 0x8815: 12}
def one(pw, name, size, mode):
    prof = rf'G:\strehl-work\tb-review-wild2\prof-{os.getpid()}'
    args = ['--headless=new', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-first-run'] if mode != 'nogl' else ['--headless=new', '--disable-gpu', '--disable-3d-apis', '--no-first-run']
    c = pw.chromium.launch_persistent_context(prof, executable_path=EDGE, headless=False, args=args, viewport=dict(width=size[0], height=size[1]), device_scale_factor=1, has_touch=size[0] < 500, java_script_enabled=mode != 'nojs', offline=True)
    net, logs = [], []
    p = c.new_page(); p.on('request', lambda r: net.append(r.url[:80]) if not r.url.startswith(('data:', 'blob:')) else None); p.on('console', lambda m: logs.append(m.text[:160])); p.on('pageerror', lambda e: logs.append('ERR ' + str(e)[:160]))
    if mode == 'gl': p.add_init_script(SPY)
    p.goto('file:///' + (B + name + '.html').replace('\\', '/').replace('//', '/')); t0 = time.time()
    r = []
    for t in ((2, 6, 14) if mode == 'gl' else (1.5,)):
        time.sleep(max(0, t - (time.time() - t0)))
        b = p.screenshot(timeout=90000); im = Image.open(io.BytesIO(b)).convert('RGB'); f = f'{O}\\{name}-{size[0]}-{mode}-{t}.png'; im.save(f)
        a = np.asarray(im).max(2); r.append((round(time.time() - t0, 1), 'mean %.1f' % a.mean(), 'lit>30 %.3f' % (a > 30).mean(), 'zero %.3f' % (a == 0).mean()))
    if mode == 'gl':
        txt = p.evaluate("[...document.querySelectorAll('p')].map(e=>[e.id,e.innerText,getComputedStyle(e).opacity,e.hidden,Math.round(e.getBoundingClientRect().left),Math.round(e.getBoundingClientRect().right)])")
        tex = p.evaluate('window.__tex'); tot = 0; L = []
        for k, (f, w, h, d) in tex.items():
            q = BYTES.get(f, 0) * w * h * d; tot += q; L.append(('0x%x' % f, w, h, d, round(q / 1e6, 1)))
        L.sort(key=lambda v: -v[4]); print(name, size, mode, r, '\n   text', txt, '\n   textures', len(L), '%.0f MB without mips' % (tot / 1e6), L[:7])
    else:
        print(name, size, mode, r, 'text:', p.inner_text('body')[:300] if mode != 'nojs' else '')
    print('   requests', net, 'log', logs[:4], flush=True)
    c.close(); shutil.rmtree(prof, ignore_errors=True)
with sync_playwright() as pw:
    for n in P[:int(sys.argv[1])] if len(sys.argv) > 1 else P:
        for size, mode in (((390, 844), 'gl'), ((1280, 800), 'gl'), ((390, 844), 'nogl'), ((390, 844), 'nojs')):
            if 'second' in n and (mode != 'gl' or size[0] > 500): continue
            try: one(pw, n, size, mode)
            except Exception as e: print(n, size, mode, 'FAILED', str(e)[:400], flush=True)
