"""What differs in the open ground of two linear masters of one animal: level, noise by scale, flatness, dots, and what the texture follows.

    python groundlook.py <crops folder> <name=run folder>[=register json] [...]      (each folder holds master.tiff and result.depth.tif)

The ground mask is the first master's (luminance blurred by 6 px under 3.2 times 0.000142, in one piece with open ground), shrunk by 60 px;
it and the patches are moved to
the other masters by the affine map of register.py (the union is cropped 1 % tighter, up to 47 px at the edges). Bands: deviation of blur(s) less blur(2 s). `period 3`: every ground cell of the depth map
(16 px) has a plane index; the cells' light, less its blur over 10 cells, is averaged by index modulo 3 and by index, and set against
the same with the indices shuffled (the null). Control for that test: 5 % added to every third plane's cells must be found.
"""
import json
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

import keyholes as K

out = sys.argv[1]
runs = [(a.split('=') + [''])[:3] for a in sys.argv[2:]]
PATCH = (('right', 8900, 2000), ('right-low', 9000, 4300), ('low', 8000, 5900), ('top-right', 6300, 150), ('left', 60, 300))
GAIN = 0.18 / 0.000142
mask = None
crops = {}
rng = np.random.default_rng(0)


def mad(v):
    return 1.4826 * float(np.median(np.abs(v - np.median(v))))


for name, folder, reg in runs:
    A = np.array(json.load(open(reg))['affine']) if reg else np.eye(2, 3)
    PT = [(n, *np.round(A @ [a, b, 1]).astype(int)) for n, a, b in PATCH]
    im = np.asarray(tifffile.memmap(folder + '/master.tiff'))
    y = im @ K.LUM
    if mask is None:
        g = K.ground(y, .000142, [(9000, 5000), (9000, 600), (2500, 150), (100, 300), (6300, 150)])
        dist1 = cv2.distanceTransform(g.astype(np.uint8), cv2.DIST_L2, 5)
        mask = True
    dist = cv2.warpAffine(dist1, A, (y.shape[1], y.shape[0]), flags=cv2.INTER_NEAREST)
    mask = dist > 60
    print('==', name)
    print('  median light x1e6: ground %.1f; by patch: %s' % (1e6 * np.median(y[mask]), ', '.join('%s %.1f (rgb %.0f %.0f %.0f)' % (
        n, 1e6 * np.median(y[b:b + 256, a:a + 256]), *(1e6 * np.median(im[b:b + 256, a:a + 256], (0, 1)))) for n, a, b in PT)))
    print('  by distance from the animal:', ', '.join('%d-%d px %.1f' % (lo, hi, 1e6 * np.median(y[(dist > lo) & (dist <= hi)])) for lo, hi in ((15, 30), (30, 60), (60, 120), (120, 240), (240, 480), (480, 960), (960, 2000)) if ((dist > lo) & (dist <= hi)).sum() > 5000))
    bl = {s: cv2.GaussianBlur(y, (0, 0), s) for s in (1, 2, 4, 8, 16, 32)}
    bl[0] = y
    k = [0, 1, 2, 4, 8, 16, 32]
    print('  deviation x1e6 by scale:', ', '.join('%s-%s px %.2f' % (a, b, 1e6 * mad((bl[a] - bl[b])[mask][::3])) for a, b in zip(k, k[1:])))
    h, w = (v // 32 * 32 for v in y.shape)
    q = y[:h, :w].reshape(h // 2, 2, w // 2, 2).mean((1, 3)).reshape(h // 32, 16, w // 32, 16).transpose(0, 2, 1, 3).reshape(h // 32, w // 32, 256)
    ok = mask[:h, :w].reshape(h // 32, 32, w // 32, 32).all((1, 3))
    m, p = np.median(q, 2)[ok], np.percentile(q, 95, axis=2)[ok]
    print('  32 px blocks: %d; median light 5/50/95 %% x1e6 %.1f %.1f %.1f; at or under zero %.2f %%; p95 over median 10/50/90 %% %.2f %.2f %.2f; flat (1.5) %.1f %%' % (
        ok.sum(), *(1e6 * np.percentile(m, (5, 50, 95))), 100 * (m <= 0).mean(), *np.percentile((p / m)[m > 0], (10, 50, 90)), 100 * ((p <= 1.5 * m) & (m > 0)).mean()))
    for pct in (5, 10, 15, 20, 25):
        f = np.percentile(np.median(q, 2), pct)
        print('    floor at %d %% of the frame %.1f: of the ground blocks dark enough %.1f %%, flat enough %.1f %%, both %.1f %%' % (
            pct, 1e6 * f, 100 * ((m > 0) & (m <= 2 * f)).mean(), 100 * (p <= 1.5 * m).mean(), 100 * ((m > 0) & (m <= 2 * f) & (p <= 1.5 * m)).mean()))
    d = (y - bl[4])
    s0 = mad(d[mask][::3])
    n, _, st, _ = cv2.connectedComponentsWithStats(((d > 8 * s0) & mask).astype(np.uint8), connectivity=8)
    n2 = cv2.connectedComponentsWithStats(((d > 50e-6) & mask).astype(np.uint8), connectivity=8)[0]
    print('  dots over 8 deviations (%.1f x1e6): %d a megapixel; over a fixed 50 x1e6: %d a megapixel' % (8e6 * s0, (n - 1) / mask.sum() * 1e6, (n2 - 1) / mask.sum() * 1e6))
    hit = (d > 4 * s0) & mask
    y2 = np.where(cv2.dilate(hit.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, cv2.GaussianBlur(np.where(hit, 0, y), (0, 0), 4) / np.maximum(cv2.GaussianBlur((~hit).astype(np.float32), (0, 0), 4), .05), y)
    q2 = y2[:h, :w].reshape(h // 2, 2, w // 2, 2).mean((1, 3)).reshape(h // 32, 16, w // 32, 16).transpose(0, 2, 1, 3).reshape(h // 32, w // 32, 256)
    m2, p2 = np.median(q2, 2)[ok], np.percentile(q2, 95, axis=2)[ok]
    lit = m > 60e-6
    print('  bright dots (over 4 deviations) cover %.2f %% of the ground; flat blocks with them %.1f %%, with them filled in %.1f %%; the same on ground over 60 x1e6: %.1f %% and %.1f %% of %d' % (
        100 * hit.sum() / mask.sum(), 100 * ((p <= 1.5 * m) & (m > 0)).mean(), 100 * ((p2 <= 1.5 * m2) & (m2 > 0)).mean(),
        100 * (p <= 1.5 * m)[lit].mean(), 100 * (p2 <= 1.5 * m2)[lit].mean(), lit.sum()))
    z = tifffile.imread(folder + '/result.depth.tif')
    z = np.squeeze(z)
    z = z[0] if z.ndim == 3 else z          # page 1: the plane index of each cell
    H, Wd = z.shape
    c = cv2.resize(np.maximum(y, 0), (Wd, H), interpolation=cv2.INTER_AREA)
    ck = cv2.erode(cv2.resize(mask.astype(np.uint8), (Wd, H), interpolation=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8)) > 0
    r = c / np.maximum(cv2.blur(c, (21, 21)), 1e-9) - 1
    iz = np.round(z.astype(float)).astype(int)
    print('  depth map', z.dtype, 'range', z[ck].min(), z[ck].max(), 'different values on the ground', len(np.unique(iz[ck])))

    def by3(v, i):
        return [float(np.mean(v[i % 3 == j])) for j in range(3)]
    v, i = r[ck], iz[ck]
    null = [np.ptp(by3(v, rng.permutation(i))) for _ in range(200)]
    print('  period 3: light by index modulo 3 %s, spread %.4f; shuffled, 95 %% under %.4f; planted 5 %%: %.4f; cells deviate by %.3f' % (
        np.round(by3(v, i), 4).tolist(), np.ptp(by3(v, i)), np.percentile(null, 95), np.ptp(by3(v + .05 * (i % 3 == 1), i)), mad(v)))
    crops[name] = {n: im[b:b + 400, a:a + 400].copy() for n, a, b in PT if n in ('right', 'right-low', 'low')}
    big = np.clip(cv2.resize(im, (1188, 792), interpolation=cv2.INTER_AREA) * GAIN, 0, 1)
    Image.fromarray((np.where(big <= .0031308, 12.92 * big, 1.055 * np.maximum(big, 1e-9) ** (1 / 2.4) - .055) * 255).astype(np.uint8)).save('C:/strehl-scratch/impl/qf-javanicafinish/work/lift-%s.png' % name.split(',')[0].replace(' ', '-'))
f = ImageFont.load_default(13)
for place in ('right-low', 'low'):
    sheet = Image.new('RGB', (len(runs) * 406 - 6, 422), (40, 40, 40))
    for i, (name, _, _) in enumerate(runs):
        v = np.clip(crops[name][place] * GAIN, 0, 1)
        sheet.paste(Image.fromarray((np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8)), (406 * i, 22))
        ImageDraw.Draw(sheet).text((406 * i + 4, 3), name + ', light x%d' % GAIN, (230, 230, 230), font=f)
    sheet.save('%s/ground-%s_master_x%d_y%d_400x1.png' % (out, place, *((9000, 4300) if place == 'right-low' else (8000, 5900))))
