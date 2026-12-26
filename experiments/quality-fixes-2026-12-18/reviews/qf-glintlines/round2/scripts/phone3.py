import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
"""My sheets for a phone, round 1 beside round 2. phone3.py scarab|dragonfly|beetle"""
import os, shutil; sys.path.insert(0, 'G:/strehl-work/qf-review-glintlines/py'); from w import *
name = sys.argv[1]; H = G/'bench'; H.mkdir(exist_ok=True)
os.environ.update(BENCH_STORE=str(H), BENCH_PROGRAM=str(G/'bin/base.exe'), BENCH_AUTHOR='qf-review-glintlines', TEMP=str(G/'temp'), TMP=str(G/'temp'), LOCALAPPDATA=str(G/'local'))
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-glintlines/scripts')
import bench; from bench import develop
from PIL import Image, ImageDraw, ImageFont
e = {'renders': [str(MASTER[name])], 'turn': 1}
if name == 'scarab': shutil.copyfile(R/'tb3-eye-and-hand/gs/owner-edits.json', H/'scarab-edits.json'); e['settings'] = str(H/'scarab-edits.json')
(H/'stacks.json').write_text(json.dumps({'stacks': {name: e}})); S = bench.stack(name)
X, Y = corner(WIN[name]); own = .5 if name == 'scarab' else 0.
SH = json.loads((G/'r2/sheet-places.json').read_text())[name]   # [[x, y, title], ...]
which = json.loads((G/f'r2/shots/{name}/which.json').read_text()); FIX = {(1820, 5552): 54, (3155, 4707): 108, (2794, 3190): 101, (2398, 4743): 63, (4869, 4976): 92}
wide = 'pits-ring-8' if name == 'scarab' else 'ring-8'
COL = [('shot', 'one single shot,\nin focus here'), ('today', 'the picture\nas it is today'), ('r1', 'today,\nguard of round 1'), ('r2', 'today,\nguard of round 2'), (wide+'-r2', ('mended pits,\nwider patch' if name == 'scarab' else 'wider glint patch')+(', guard 2' if name == 'scarab' else ',\nguard of round 2'))]
def shot(x, y):
    k = FIX.get((x, y), which[f'{x},{y}'][0]); f = G/f'r2/shots/{name}/{x}-{y}-{k}.npy'
    if not f.is_file(): k = which[f'{x},{y}'][0]; f = G/f'r2/shots/{name}/{x}-{y}-{k}.npy'
    print((x, y), 'shot', k, 'of', which[f'{x},{y}'], flush=True); return np.load(f), (x-44, y-44)
def lay(a, x0, y0, trim=0):
    def f(p):
        o = p.light.copy(); (px, py), (hh, ww) = p.at, a.shape[:2]; q0, r0, q1, r1 = max(px, x0+trim), max(py, y0+trim), min(px+o.shape[1], x0+ww-trim), min(py+o.shape[0], y0+hh-trim)
        if q0 < q1 and r0 < r1: o[r0-py:r1-py, q0-px:q1-px] = a[r0-y0:r1-y0, q0-x0:q1-x0]
        return o
    return f
TONES = [("at the owner's settings" if name == 'scarab' else 'as Strehl develops it', own), ('2.5 stops darker: is the glint whole?', own-2.5), ('2 stops brighter: is the ground clean?', own+2)]
HALF, Z, GAP = 34, 3, 6; C = 2*HALF*Z; f1, f2, f3 = (ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', s) for s in (24, 17, 15)); HT = 88+3*(24+C); W_ = len(COL)*(C+GAP)
im = Image.new('RGB', (W_, len(SH)*(HT+18))); dr = ImageDraw.Draw(im); arrs = {a: np.load(G/f'cols/{name}/{a}.npy') for a, _ in COL[1:]}
for r, (x, y, title) in enumerate(SH):
    top = r*(HT+18); dr.text((4, top), f'Place {r+1}: {title}', (90, 190, 230), f1); s, at = shot(x, y)
    for c, (a, t) in enumerate(COL):
        dr.text((c*(C+GAP)+4, top+34), t, (235,)*3, f2); fn = lay(s, *at) if a == 'shot' else lay(arrs[a], X, Y, 0 if name == 'scarab' else 112)
        for j, (tone, ev) in enumerate(TONES):
            q = np.asarray(develop(fn, {'exposure': ev}, like=S).crop((x-HALF, y-HALF, 2*HALF, 2*HALF)))/257; q = q.round().astype(np.uint8); im.paste(Image.fromarray(q.repeat(Z, 0).repeat(Z, 1)), (c*(C+GAP), top+88+j*(24+C)+24))
            if c == 0: dr.text((4, top+88+j*(24+C)+2), tone, (160,)*3, f3)
im.save(G/f'r2/{name}-for-a-phone-2.png', optimize=True); print(im.size)
