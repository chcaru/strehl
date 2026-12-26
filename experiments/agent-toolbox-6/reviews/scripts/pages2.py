import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# part two: live and peak texture memory (with deletes), the words as drawn, a card that is lost twice, no WebGL 2, no scripts
import os, time, shutil, numpy as np, io
from PIL import Image
from playwright.sync_api import sync_playwright
assert not os.path.exists(r'C:\strehl-scratch\impl\locks\quiet.flag'), 'quiet'
B = 'file:///G:/strehl-work/tb-wild2/bundle/'; O = 'G:/strehl-work/tb-review-wild2/pages/'; os.makedirs(O, exist_ok=True)
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
P = ['02-it-has-eyes-again', '05-any-crumb-of-it', '06-one-stroke', '08-unstirred', '11-only-while-it-moves', '05-any-crumb-of-it-second', '11-only-while-it-moves-second']
SPY = """
(()=>{const G=WebGL2RenderingContext.prototype,S=new Map(),cur={};let unit=0;window.__peak=0;window.__gl=null;
const Y={0x8058:4,0x8C43:4,0x881A:8,0x8814:16,0x822F:4,0x8230:8,0x822D:2,0x822E:4,0x8229:1,0x822B:2,0x8C41:3,0x8051:3,0x1908:4,0x1907:3,0x8C3A:4,0x881B:6,0x8815:12};
const sum=()=>{let t=0;for(const v of S.values())t+=v;return t/1e6};window.__mb=sum;
const w=(n,f)=>{const o=G[n];G[n]=function(...v){window.__gl=this;f.call(this,v);const r=o.apply(this,v);window.__peak=Math.max(window.__peak,sum());return r}};
w('activeTexture',v=>unit=v[0]);w('bindTexture',v=>cur[unit+'_'+v[0]]=v[1]);w('deleteTexture',v=>S.delete(v[0]));
const put=(v,l,f,a,b,d)=>{const t=cur[unit+'_'+v[0]];if(t&&l==0)S.set(t,(Y[f]||4)*a*b*d)};
w('texImage2D',v=>v.length>=9?put(v,v[1],v[2],v[3],v[4],1):put(v,v[1],v[2],v[5].width,v[5].height,1));
w('texStorage2D',v=>put(v,0,v[2],v[3],v[4],1));w('texStorage3D',v=>put(v,0,v[2],v[3],v[4],v[5]));w('texImage3D',v=>put(v,v[1],v[2],v[3],v[4],v[5]));
})();"""
def shot(p, f=None):
    im = Image.open(io.BytesIO(p.screenshot(timeout=90000))).convert('RGB'); im.save(O + f) if f else None; return np.asarray(im).astype(int)
def ctx(pw, prof, mode='gl', size=(390, 844)):
    a = ['--headless=new', '--no-first-run'] + (['--disable-gpu', '--disable-3d-apis'] if mode == 'nogl' else ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    return pw.chromium.launch_persistent_context(prof, executable_path=EDGE, headless=False, args=a, viewport=dict(width=size[0], height=size[1]), device_scale_factor=1, java_script_enabled=mode != 'nojs', offline=True)
prof = rf'G:\strehl-work\tb-review-wild2\prof-{os.getpid()}'
MB = lambda p: 'now %.0f peak %.0f MB' % (p.evaluate('__mb()'), p.evaluate('__peak'))
with sync_playwright() as pw:
    c = ctx(pw, prof)
    for n in P:
        p = c.new_page(); err = []; net = []; p.on('pageerror', lambda e: err.append(str(e)[:120])); p.on('request', lambda r: net.append(r.url[:60]) if not r.url.startswith(('data:', 'blob:')) else None)
        p.add_init_script(SPY); p.goto(B + n + '.html'); time.sleep(2.5); a = shot(p, n + '-rest.png')
        w = p.evaluate("['mark','do'].map(i=>{const e=document.getElementById(i),s=getComputedStyle(e),b=e.getBoundingClientRect();return [e.innerText,s.fontSize,s.color,s.opacity,Math.round(b.left),Math.round(b.right),Math.round(b.height),e.scrollWidth<=innerWidth]})")
        print('==', n, 'lit', round(float((a.max(2)[:740] > 30).mean()), 3), 'requests', len(net), MB(p), '\n  ', w)
        if n[:2] == '05':
            p.mouse.move(200, 400); p.mouse.down(); time.sleep(6); shot(p, n + '-held.png'); print('   held 6 s', MB(p)); p.mouse.up(); time.sleep(.5)
            p.mouse.click(150, 600); time.sleep(5); shot(p, n + '-broken.png'); print('   broken', MB(p))
            p.mouse.click(120, 260); time.sleep(3); print('   broken again', MB(p)); time.sleep(16); shot(p, n + '-later.png'); print('   20 s later', MB(p))
        for k in (1, 2):
            p.evaluate("(document.getElementById('c').getContext('webgl2')||__gl).getExtension('WEBGL_lose_context').loseContext()"); time.sleep(3.5 if k == 1 else 1.5)
            b = shot(p, n + f'-lost{k}.png'); print('   lost', k, 'times: lit', round(float((b.max(2) > 30).mean()), 3), 'sentence:', p.evaluate("(e=>e.hidden?null:e.innerText)(document.getElementById('no'))"), 'loads', len(net))
        time.sleep(3); print('   loads in the end', len(net), 'errors', err[:3], flush=True); p.close()
    c.close(); shutil.rmtree(prof, ignore_errors=True)
    for mode in ('nogl', 'nojs'):
        c = ctx(pw, prof, mode)
        for n in P[:5]:
            p = c.new_page(); p.goto(B + n + '.html'); time.sleep(1.2); shot(p, f'{n}-{mode}.png'); print(mode, n, p.inner_text('body')[:260].replace('\n', ' | ') if mode == 'nogl' else 'see picture', flush=True); p.close()
        c.close(); shutil.rmtree(prof, ignore_errors=True)
L = [n + s for n in P[:5] for s in ('-rest.png', '-lost2.png')]
S = Image.new('RGB', (10 * 395, 844)); [S.paste(Image.open(O + f), (i * 395, 0)) for i, f in enumerate(L)]; S.save('G:/strehl-work/tb-review-wild2/frames/pages2.jpg', quality=88)
L = [n + '-nojs.png' for n in P[:5]] + [P[1] + s for s in ('-held.png', '-broken.png', '-later.png')] + [P[5] + '-broken.png', P[6] + '-rest.png']
S = Image.new('RGB', (10 * 395, 844)); [S.paste(Image.open(O + f), (i * 395, 0)) for i, f in enumerate(L)]; S.save('G:/strehl-work/tb-review-wild2/frames/pages3.jpg', quality=88)
