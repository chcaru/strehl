"""Lane rig, night 7: native crops of the same places from F1, C1 and F2 (and P if rendered), one display transform.

    python -I n7crops.py OUT_DIR [TAG ...]       default tags F1 C1 F2

Masters: C:/strehl-scratch/impl/rig-night7/render/out/<tag>/master.tiff (linear, as installed). Places are chosen by
rule on F1's master before looking:
1. texture-1: the 384 px window (on a 128 px grid, inside the subject) with the most green high-pass energy;
2. texture-2: the next such window at least 1200 px from the first;
3. glint: the window around the brightest green sample of F1 that is a local peak at least 4 times its 15 px median.
Each other master is placed on F1 by a whole-pixel shift from phase correlation over a 1536 px window around each place
(no resampling). Display: texture crops scale F1's subject 99.5th-percentile luminance to 0.9; the glint crop scales
F1's glint peak (green) to 1.0; the sRGB curve, 8 bits; the same transform for every arm. Crops are 384 px. Writes
<place>-<tag>.png, <place>-strip.png (the arms side by side, 4 px gaps, in the order given) and crops.json (origins in
each master's own pixels, sizes, shifts, gains).
"""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import median_filter, uniform_filter

OUT = pathlib.Path('C:/strehl-scratch/impl/rig-night7/render/out')
S = 384
dst = pathlib.Path(sys.argv[1])
tags = sys.argv[2:] or ['F1', 'C1', 'F2']
dst.mkdir(parents=True, exist_ok=True)


def load(tag):
    m = tifffile.imread(str(OUT / tag / 'master.tiff'))
    return np.nan_to_num(m[..., :3].astype(np.float32))


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


ref = load(tags[0])
H, W = ref.shape[:2]
g = ref[..., 1]
lum = 0.2126 * ref[..., 0] + 0.7152 * ref[..., 1] + 0.0722 * ref[..., 2]
p995 = float(np.percentile(lum[lum > np.percentile(lum, 50)], 99.5))
subject = lum > 0.05 * p995
hp = (g - uniform_filter(g, 5)) ** 2
places = []
best = []
for y in range(0, H - S, 128):
    for x in range(0, W - S, 128):
        if subject[y:y + S, x:x + S].mean() < 0.9:
            continue
        best.append((float(hp[y:y + S, x:x + S].sum()), x, y))
best.sort(reverse=True)
places.append(('texture-1', best[0][1], best[0][2]))
for e, x, y in best[1:]:
    if np.hypot(x - best[0][1], y - best[0][2]) >= 1200:
        places.append(('texture-2', x, y))
        break
small = g[::1, ::1]
med = median_filter(small, size=15)
peak = (small >= cv2.dilate(small, np.ones((5, 5), np.uint8))) & (small > 4 * np.maximum(med, 1e-6)) & subject
ys, xs = np.nonzero(peak)
i = int(np.argmax(small[ys, xs]))
gy, gx = int(ys[i]), int(xs[i])
gpeak = float(small[gy, gx])
places.append(('glint', int(np.clip(gx - S // 2, 0, W - S)), int(np.clip(gy - S // 2, 0, H - S))))

others = {t: load(t) for t in tags[1:]}
rec = {'tags': tags, 'size': S, 'f1_subject_p995_lum': p995, 'glint_peak_green': gpeak, 'glint_at': [gx, gy],
       'places': []}
for name, x, y in places:
    gain = 0.9 / p995 if name != 'glint' else 1.0 / gpeak
    crops, row = [], {'place': name, 'origin_ref': [x, y], 'gain': gain, 'arms': {}}
    R = 1536
    cx0, cy0 = int(np.clip(x + S // 2 - R // 2, 0, W - R)), int(np.clip(y + S // 2 - R // 2, 0, H - R))
    a = ref[cy0:cy0 + R, cx0:cx0 + R, 1]
    win = cv2.createHanningWindow((R, R), cv2.CV_32F)
    for t in tags:
        img = ref if t == tags[0] else others[t]
        dx = dy = 0
        resp = None
        if t != tags[0]:
            b = img[cy0:cy0 + R, cx0:cx0 + R, 1]
            (sx, sy), resp = cv2.phaseCorrelate(np.log1p(np.clip(np.nan_to_num(a), 0, None) * 100).astype(np.float32),
                                                np.log1p(np.clip(np.nan_to_num(b), 0, None) * 100).astype(np.float32), win)
            dx, dy = int(round(sx)), int(round(sy))
        ox, oy = int(np.clip(x + dx, 0, img.shape[1] - S)), int(np.clip(y + dy, 0, img.shape[0] - S))
        c = img[oy:oy + S, ox:ox + S] * gain
        u8 = (srgb(c) * 255 + 0.5).astype(np.uint8)
        Image.fromarray(u8).save(dst / ('%s-%s.png' % (name, t)))
        crops.append(u8)
        row['arms'][t] = {'origin': [ox, oy], 'shift': [dx, dy], 'phase_response': resp}
    strip = np.zeros((S, len(crops) * S + 4 * (len(crops) - 1), 3), np.uint8)
    for k, c in enumerate(crops):
        strip[:, k * (S + 4):k * (S + 4) + S] = c
    Image.fromarray(strip).save(dst / ('%s-strip.png' % name))
    rec['places'].append(row)
(dst / 'crops.json').write_text(json.dumps(rec, indent=1))
print(json.dumps(rec['places'], indent=None)[:1500])
