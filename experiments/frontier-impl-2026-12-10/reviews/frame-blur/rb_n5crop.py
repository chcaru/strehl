"""Review of round 14: what Qa 0.93 (night 5's S-after) looks like at native scale.

  python rb_n5crop.py <codec exe> <n5.json dir: measure dir> <out png>

The S-after frame whose Qa against the lane's reference is nearest the block median (rb_n5's `Saft vs lane`, frame
order as rb_n5 reads them), its plane's member 1 of A1 and of A2 (still arms) at the same focus. First green lattice,
native lattice pixels; a 384 x 384 window at the place with the most high-band power in A1's frame (no clipped site;
rb_panels.place on A1 alone), each frame's window moved by its integer shift against A1 (phase correlation of the
central 1024 px). Panels left to right: A = A1 member 1, B = A2 member 1, C = the S-after frame. One display transform:
linear over A's 99.9th percentile in the window, clipped, sRGB curve. Origins printed.
"""
import gzip
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import rb_panels  # noqa: E402
import rb_n4points as P  # noqa: E402

codec, mdir, outp = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
N5 = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night5')
STK = {'A1': 'stack-1797245186087-52011', 'A2': 'stack-1797246709362-52011', 'Saft': 'stack-1797248580275-52011'}


def rows(tag):
    g = {}
    for l in gzip.open(mdir / ('rows-%s.jsonl.gz' % tag), 'rt'):
        r = json.loads(l)
        if r['tier'] == 'base':
            g.setdefault(r['ordinal'], {}).setdefault(r['group'], []).append(r)
    return {o: sorted([v for v in gs.values() if len(v) == 4][-1], key=lambda r: r['member'])
            for o, gs in g.items() if any(len(v) == 4 for v in gs.values())}


n5 = json.load(open(HERE.parent / 'results' / 'night5' / 'n5.json'))
q = n5['Saft vs lane']
R = {t: rows(t) for t in STK}
frames = [(o, m) for o, ms in R['Saft'].items() for m in ms]
med = float(np.median(q))
i = int(np.argmin([abs(v - med) for v in q]))
o, m = frames[i]
rb_panels.TMP.mkdir(parents=True, exist_ok=True)
a, top = rb_panels.green(N5 / STK['A1'] / R['A1'][o][0]['frame'], codec)
b, _ = rb_panels.green(N5 / STK['A2'] / R['A2'][o][0]['frame'], codec)
c, _ = rb_panels.green(N5 / STK['Saft'] / m['frame'], codec)
C = 384
y0, x0 = rb_panels.place([a, a, a, a], top) if False else (None, None)
# place on A alone: the 384 window with most high-band power, no clipped site
hp = a - (np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 4
e = hp ** 2
clip = a >= top
best, at = -1, None
for y in range(256, a.shape[0] - 256 - C, C // 2):
    for x in range(256, a.shape[1] - 256 - C, C // 2):
        if clip[y:y + C, x:x + C].any():
            continue
        v = e[y:y + C, x:x + C].sum() / max(a[y:y + C, x:x + C].mean(), 1.0) ** 2
        if v > best:
            best, at = v, (y, x)
y0, x0 = at
cA = P.centre(a)
crops, origins = [], []
for img in (a, b, c):
    sy, sx = P.shift(P.centre(img), cA)
    yy, xx = y0 + int(round(sy)), x0 + int(round(sx))
    crops.append(img[yy:yy + C, xx:xx + C])
    origins.append([yy, xx])
hi = float(np.percentile(crops[0], 99.9))
img = np.full((C, 3 * C + 8), 255, np.uint8)
for j, cr in enumerate(crops):
    t = np.clip(cr / hi, 0, 1)
    t = np.where(t <= 0.0031308, 12.92 * t, 1.055 * t ** (1 / 2.4) - 0.055)
    img[:, j * (C + 4):j * (C + 4) + C] = (t * 255 + 0.5).astype(np.uint8)
im = Image.fromarray(img).convert('RGB')
d = ImageDraw.Draw(im)
for j, L in enumerate('ABC'):
    d.rectangle([j * (C + 4), 0, j * (C + 4) + 14, 14], fill=(255, 255, 0))
    d.text((j * (C + 4) + 3, 1), L, fill=(0, 0, 0))
im.save(outp)
print(json.dumps(dict(plane=o, focus=m['focus'], A=R['A1'][o][0]['frame'], B=R['A2'][o][0]['frame'], C=m['frame'],
                      C_member=m['member'], C_Qa=q[i], block_median=med, origins_lattice_yx=origins, size=C,
                      display_max=hi)))
