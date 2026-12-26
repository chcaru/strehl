"""The two tall sheets, in the layout of the reviewer's. phone.py <dragonfly|scarab>"""
import shutil
from fin import *
import cv2
from bench import develop
from PIL import Image, ImageDraw, ImageFont
R_ = pathlib.Path('G:/strehl-work'); n = sys.argv[1]; F = ME/'fin'/n; X, Y = json.loads((F/'origin.json').read_text())
MASTER = {'scarab': R_/'qf-glintring/out/unset-gs/master.tiff', 'dragonfly': R_/'qf-glintring/out/unset-dfly/master.tiff'}
PL = {'dragonfly': [((1820, 5552), 'Place 1: a lit hair over a glint'), ((3155, 4707), 'Place 2: a ridge'), ((2836, 2718), 'Place 3: ground beside a small glint')], 'scarab': [((4137, 4517), 'Place 1: two gold glints'), ((4595, 4212), 'Place 2: one gold glint in its pit'), ((4869, 4976), 'Place 3: a small glint beside a lit bristle')]}[n]
COL = {'dragonfly': [('shot', 'one single shot,\nthe line in focus'), ('layer-off', 'without the\nglint patch'), ('today', 'the picture\nas it is today'), ('today+guard', 'today, with\nthe guard'), ('ring-8+guard', 'wider glint patch,\nwith the guard')],
       'scarab': [('shot', 'one single shot,\nthe glint in focus'), ('today', 'the picture\nas it is today'), ('pits-ring-8', 'mended pits,\nwider glint patch'), ('pits-ring-8+guard', 'the same,\nwith the guard')]}[n]
entry = {'renders': [str(MASTER[n])], 'turn': 1}
if n == 'scarab': shutil.copyfile(R_/'tb3-eye-and-hand/gs/owner-edits.json', H/'scarab-edits.json'); entry['settings'] = str(H/'scarab-edits.json')
(H/'stacks.json').write_text(json.dumps({'stacks': {n: entry}})); S = bench.stack(n)
def place(a, x0_, y0_, trim):
    def light(p):
        o = p.light.copy(); (px, py), (h, w) = p.at, a.shape[:2]; x0, y0, x1, y1 = max(px, x0_+trim), max(py, y0_+trim), min(px+o.shape[1], x0_+w-trim), min(py+o.shape[0], y0_+h-trim)
        if x0 < x1 and y0 < y1: o[y0-py:y1-py, x0-px:x1-px] = a[y0-y0_:y1-y0_, x0-x0_:x1-x0_]
        return o
    return light
own = .5 if n == 'scarab' else 0.; TONES = [('as Strehl develops it' if n == 'dragonfly' else "at the owner's settings", own), ('2.5 stops darker: is the glint whole?', own-2.5), ('2 stops brighter: is the ground clean?', own+2)]
HALF, Z = 34, 4; C = 2*HALF*Z; f1, f2, f3 = (ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', s) for s in (26, 19, 17)); G = 6; W_ = len(COL)*(C+G); HT = 96+3*(26+C); im = Image.new('RGB', (W_, len(PL)*(HT+20))); d = ImageDraw.Draw(im); keep = {}
for r, ((x, y), title) in enumerate(PL):
    top = r*(HT+20); d.text((4, top), title, (90, 190, 230), f1)
    for c, (a, t) in enumerate(COL):
        d.text((c*(C+G)+4, top+36), t, (235, 235, 235), f2)
        if a == 'shot': s = np.load(F/f'shot-{x}-{y}.npy' if (F/f'shot-{x}-{y}.npy').exists() else B/f'fin/first/{n}/shot-{x}-{y}.npy'); h = s.shape[0]//2; fn = place(s, x-h, y-h, 0)
        else: fn = place(np.load(F/f'{a}.npy'), X, Y, 112)
        for k, (tone, ev) in enumerate(TONES):
            q = np.asarray(develop(fn, {'exposure': ev}, like=S).crop((x-HALF, y-HALF, 2*HALF, 2*HALF)))/257; q = q.round().astype(np.uint8); im.paste(Image.fromarray(q.repeat(Z, 0).repeat(Z, 1)), (c*(C+G), top+96+k*(26+C)+26))
            if c == 0: d.text((4, top+96+k*(26+C)+1), tone, (160, 160, 160), f3)
im.save(ME/f'work/{n}-for-a-phone.png', optimize=True); print(im.size)
