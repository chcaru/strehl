"""128 px blocks carrying the display fine-band change (fine-display.py's domain, band and classes):
for core and ring, the blocks with the largest off - on energy, and their cumulative share of the
class's net change. Writes the top 24 of each class ([x, y, 128]) to <out.json> if given.

  python blocks.py <off> <on> <dump> <off log> [out.json] [--kept]

--kept: only pixels cheapgate.py keeps (farther than 2 px from the off render's disc edges and 3 px
from its dark holes in clipped glare).
"""
import json
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage

kept = '--kept' in sys.argv
sys.argv = [a for a in sys.argv if a != '--kept']
off, on, dump, log = sys.argv[1:5]
white = float(re.search(r'^tone +: black \S+, white ([0-9.]+) \(linear\)', open(log).read(), re.M).group(1))
A = tifffile.memmap(off)
B = tifffile.memmap(on)
meta = json.load(open(dump + '.json'))
mask = np.fromfile(dump + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
H, W = A.shape[:2]
S = 128
band = lambda f: ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)


def disp(g):
    v = np.clip(g / white, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


rows = []
for y0 in range(0, H - H % S, 1024):
    y1 = min(y0 + 1024, H - H % S)
    ya, yb = max(0, y0 - 8), min(H, y1 + 8)
    go = np.asarray(A[ya:yb, :, 1], np.float64)
    da, db = disp(go), disp(np.asarray(B[ya:yb, :, 1], np.float64))
    a = band(da)[y0 - ya:y0 - ya + y1 - y0, :W - W % S] ** 2
    b = band(db)[y0 - ya:y0 - ya + y1 - y0, :W - W % S] ** 2
    m = np.repeat(np.repeat(mask[y0 // 2:y1 // 2], 2, 0), 2, 1)[:, :W - W % S]
    if kept:
        Sd = (ndimage.gaussian_filter(da, 1.5) - ndimage.gaussian_filter(db, 1.5)) > 0.02
        edge = (Sd & (ndimage.distance_transform_edt(Sd) <= 2)) | (~Sd & (ndimage.distance_transform_edt(~Sd) <= 2))
        hole = (go < 0.3 * white) & (ndimage.gaussian_filter((go >= white).astype(np.float64), 2.0) >= 0.4)
        ex = (edge | (ndimage.distance_transform_edt(~hole) <= 3))[y0 - ya:y0 - ya + y1 - y0, :W - W % S]
        m = np.where(ex, 0.0, m)
    h, w = m.shape
    r = lambda f: f.reshape(h // S, S, w // S, S).sum((1, 3))
    for cname, sel in (('core', m >= 0.99), ('ring', (m > 0) & (m < 0.99))):
        sa, sb = r(a * sel), r(b * sel)
        for i in range(h // S):
            for j in range(w // S):
                rows.append((cname, j * S, y0 + i * S, sa[i, j], sb[i, j]))
out = []
for cname in ('core', 'ring'):
    rr = [x for x in rows if x[0] == cname]
    tot = sum(x[3] for x in rr)
    loss = sum(x[3] - x[4] for x in rr)
    rr.sort(key=lambda x: -(x[3] - x[4]))
    out += [[x[1], x[2], S] for x in rr[:24]]
    print(cname, 'total off', round(tot, 1), 'net loss', round(loss, 1))
    c = 0
    for x in rr[:24]:
        c += x[3] - x[4]
        print('  block', x[1], x[2], 'off', round(x[3], 2), 'on/off', round(x[4] / x[3], 3), 'cum share of net loss', round(c / loss, 3))
if len(sys.argv) > 5:
    json.dump(out, open(sys.argv[5], 'w'))
