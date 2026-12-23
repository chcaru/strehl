"""Question 3: at a small turn the kernel's loss comes and goes across the picture (period 1/sin(turn)). How large in the
owner's own plate (0.7 degrees, period 82 px), and can it be seen? Reads the author's 16-bit plate; no render."""
import math

import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import gaussian_filter, uniform_filter

import q3
from rv import *  # noqa: F403

res = {}
rng = np.random.default_rng(5)
noise = 1 + 0.01 * rng.standard_normal((q3.N, q3.N))
for a in (0.2, 0.5, 0.7):
    for n, k, t in (('Catmull-Rom', q3.cr, 4), ('Lanczos 3', q3.l3, 6)):
        o = q3.turn(noise, a, k, t)
        o = (o - o.mean()) / 0.01
        local = np.sqrt(uniform_filter(o ** 2, 13))[20:-20, 20:-20]
        res['white noise, %g degrees, %s: local strength, 1 to 99 %%' % (a, n)] = [round(float(v), 3) for v in np.percentile(local, (1, 99))]
A = pathlib.Path('C:/strehl-scratch/impl/qf-plate/proof/plates')
print(sorted(p.name for p in A.glob('*.tif')))
f = next(p for p in A.glob('*.tif') if 'gold' in p.name)
pic = tifffile.imread(f, key=0)[..., 1].astype(np.float32) / 65535
print(f.name, pic.shape)
hp = pic - gaussian_filter(pic, 1.0)
ang = math.radians(0.7)
h, w = pic.shape
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
# Photograph coordinates of each plate pixel (straighten +0.7 in the older sign).
for sign in (1, -1):
    c, s = math.cos(ang), sign * math.sin(ang)
    dx, dy = xx + 0.5 - w / 2, yy + 0.5 - h / 2
    px, py = 4616.123 + c * dx - s * dy, 3220.507 + s * dx + c * dy
    fx, fy = np.abs((px - 0.5) % 1 - 0.5), np.abs((py - 0.5) % 1 - 0.5)      # 0.5: on a pixel; 0: half way between two
    lit = (gaussian_filter(pic, 6) > 0.15) & (gaussian_filter(pic, 6) < 0.7)
    lum = gaussian_filter(pic, 6)
    rel = hp ** 2 / (lum ** 2 + 1e-6)
    bins = [((fx + fy) >= lo) & ((fx + fy) < lo + 0.1) & lit for lo in np.arange(0, 1, 0.1)]
    r = [float(np.sqrt(np.median(rel[b]))) if b.sum() > 1000 else None for b in bins]
    res['green-gold plate, fine contrast by the sample\'s place (0 half way, 1 on a pixel), sign %d' % sign] = [None if v is None else round(v, 5) for v in r]
# A native crop where fine texture is even: the busiest lit 384 px tile.
e = uniform_filter(np.where(lit, np.sqrt(rel), 0), 384)
e[:200] = e[-200:] = 0
e[:, :200] = e[:, -200:] = 0
cy, cx = np.unravel_index(np.argmax(e), e.shape)
full = tifffile.imread(f, key=0)
crop = full[cy - 192:cy + 192, cx - 192:cx + 192]
(W / 'crops').mkdir(exist_ok=True)
Image.fromarray((crop >> 8).astype(np.uint8)).save(W / 'crops' / 'grid-gold-0.7.png')
m = hp[cy - 192:cy + 192, cx - 192:cx + 192]
Image.fromarray(np.uint8(np.clip(128 + m * 128 / (3 * m.std()), 0, 255))).save(W / 'crops' / 'grid-gold-0.7-fine.png')
res['crop at'] = [int(cx), int(cy)]
keep('small turns', res)
