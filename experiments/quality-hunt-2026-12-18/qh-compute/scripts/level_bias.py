"""Lane qh-compute, entry 02: the restoration's square-root domain moves the level of textured areas.

    python -I level_bias.py <restored master> <unrestored master> <lead1.json> <out.json> [<corrected master out>]

1. Reading: per tile class (lead1 classes), the restored over unrestored tile mean by channel.
2. Cause (emulation): today's delivered green response (rich class, per ring) applied to the unrestored tile
   in the square-root domain, (K * sqrt(x + o))^2 - o with o = 25 DN in master units, against the same
   response applied linearly (the placebo). The emulation's level ratio must track the engine's across tiles.
3. The prototype correction, on the restored master: out' = out - G_s * (out - L), L the unrestored master
   with the same delivered response applied linearly (per channel, the rich class's ring medians) to the
   layer capped at 4 x the local body, the excess added back unfiltered (the engine's glint carry,
   emulated), G_s a Gaussian of s = 4 px taken over samples away from glints only (smooth_bias). It removes what the square root added at low frequency and keeps the restored
   detail. Readings on rich tiles: level ratio against the unrestored, and the amplitude by band against
   today's (the price in detail, which must stay within 1 % above 0.10 cycles/px).
With a last argument the corrected master is written (a copy of the restored master's file, tags kept).
"""
import json
import shutil
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

sys.path.insert(0, __file__.rsplit('\\', 1)[0] if '\\' in __file__ else '.')
import qhc  # noqa: E402

rest_p, off_p, l1p, out_p = sys.argv[1:5]
wr = sys.argv[5] if len(sys.argv) > 5 else None
a = tifffile.memmap(rest_p)
b = tifffile.memmap(off_p)
L1 = json.load(open(l1p))
rich = L1['rich']
cen = [0.0] + rich['green_ring_gain']['centres']
lifts = [qhc.interp_gain(cen, [1.0] + [v if v == v else 1.0 for v in
                                       (rich[k] if k else rich['green_ring_gain']['median'])])
         for k in ('red_ring_gain', None, 'blue_ring_gain')]
OFF = 25.0 / 14848.0
CAP = 4.0  # BODY_CAP: the engine filters min(x, 4 x body) and carries the excess (STREHL_RESTORE_GLINTS=carry)


def body_map(x, block=32):
    """The engine's local body level, emulated: the median of 32 px blocks, the largest of each block's 3 x 3
    neighbourhood, interpolated (optical-restore.rs body_blocks / body_at)."""
    from scipy.ndimage import maximum_filter, zoom
    h, w = x.shape
    bh, bw = max(1, h // block), max(1, w // block)
    g = np.array([[np.median(x[i * block:(i + 1) * block, j * block:(j + 1) * block]) for j in range(bw)]
                  for i in range(bh)])
    g = maximum_filter(g, size=3, mode='nearest')
    up = zoom(g, (h / bh, w / bw), order=1)
    return np.maximum(up[:h, :w], 0)


def smooth_bias(d, x, s=4.0):
    """The level change d (restored - linear reference) smoothed at s px from samples away from glints only
    (normalised convolution: glint samples, x over 4 x the body, grown 4 px, carry no weight), so that a
    glint, where the square-root and linear treatments differ most, does not paint its surround."""
    from scipy.ndimage import binary_dilation
    m = binary_dilation(x > CAP * body_map(x), iterations=4)
    w = (~m).astype(float)
    return gaussian_filter(d * w, s, mode='reflect') / np.maximum(gaussian_filter(w, s, mode='reflect'), 1e-3)


def linear_ref(x, lift, pad):
    """Today's response applied linearly, with the engine's glint split: the capped layer filtered, the
    excess over 4 x the body added back unfiltered."""
    cap = CAP * body_map(x)
    capped = np.minimum(x, cap)
    return qhc.radial_filter(capped, lift, pad=pad) + (x - capped)  # 25 DN over the green white-to-black span; a stand-in for the engine's norm.scale
S = 4.0
P = 96
res = {'classes': {}, 'emulation': {}, 'correction': {}}
for cls in ('smooth', 'faint', 'middle', 'rich'):
    r = []
    for y, x in L1['class_tiles'][cls]:
        ta = np.asarray(a[y:y + 256, x:x + 256, :3], float).mean((0, 1))
        tb = np.asarray(b[y:y + 256, x:x + 256, :3], float).mean((0, 1))
        r.append((ta / tb).tolist())
    r = np.array(r)
    res['classes'][cls] = {'n': len(r), 'median': np.median(r, 0).tolist(), 'q10': np.percentile(r, 10, 0).tolist(),
                           'q90': np.percentile(r, 90, 0).tolist()}
    print('level restored/unrestored', cls, len(r), 'median R,G,B', np.round(np.median(r, 0), 4),
          'q10', np.round(np.percentile(r, 10, 0), 4), 'q90', np.round(np.percentile(r, 90, 0), 4))
eng, sq, lin, cor = [], [], [], []
band_today, band_cor = [], []
H, W, _ = a.shape
for y, x in L1['class_tiles']['rich']:
    if y < P or x < P or y + 256 + P > H or x + 256 + P > W:
        continue
    A = np.asarray(a[y - P:y + 256 + P, x - P:x + 256 + P, :3], float)
    B = np.asarray(b[y - P:y + 256 + P, x - P:x + 256 + P, :3], float)
    e, s_, l_, c_ = [], [], [], []
    for c in range(3):
        base = B[P:-P, P:-P, c].mean()
        rt = np.sqrt(np.maximum(B[:, :, c], 0) + OFF)
        o_sq = np.maximum(qhc.radial_filter(rt, lifts[c], pad=P), 0) ** 2 - OFF
        Lc = linear_ref(B[:, :, c], lifts[c], P)
        corr = A[:, :, c] - smooth_bias(A[:, :, c] - Lc, B[:, :, c], S)
        e.append(A[P:-P, P:-P, c].mean() / base)
        s_.append(o_sq[P:-P, P:-P].mean() / base)
        l_.append(Lc[P:-P, P:-P].mean() / base)
        c_.append(corr[P:-P, P:-P].mean() / base)
        if c == 1:
            pt = qhc.radial_power(A[P:-P, P:-P, c])
            pc = qhc.radial_power(corr[P:-P, P:-P])
            band_today.append(pt)
            band_cor.append(pc)
    eng.append(e); sq.append(s_); lin.append(l_); cor.append(c_)
eng, sq, lin, cor = map(np.array, (eng, sq, lin, cor))
for name, v in (('engine', eng), ('emulated square-root lift', sq), ('emulated linear lift (placebo)', lin),
                ('corrected', cor)):
    res['emulation'][name] = {'median': np.median(v, 0).tolist(),
                              'corr_with_engine_G': float(np.corrcoef(eng[:, 1], v[:, 1])[0, 1])}
    print('%-32s median R,G,B %s; corr with the engine over tiles (G) %.3f' % (
        name, np.round(np.median(v, 0), 4), np.corrcoef(eng[:, 1], v[:, 1])[0, 1]))
ratio = np.sqrt(np.nanmedian(np.array(band_cor) / np.array(band_today), axis=0))
cc = qhc.ring_centres()
for lo, hi in ((0.02, 0.06), (0.06, 0.10), (0.10, 0.15), (0.15, 0.30), (0.30, 0.43)):
    m = (cc >= lo) & (cc < hi)
    res['correction']['%.2f-%.2f' % (lo, hi)] = float(np.nanmean(ratio[m]))
print('corrected over today, green amplitude by band:', res['correction'])
json.dump(res, open(out_p, 'w'), indent=1)
if wr:
    shutil.copyfile(rest_p, wr)
    m = tifffile.memmap(wr, mode='r+')
    Bk = 1536
    for c in range(3):
        for y in range(0, H, Bk):
            for x in range(0, W, Bk):
                y0, y1 = max(0, y - P), min(H, y + Bk + P)
                x0, x1 = max(0, x - P), min(W, x + Bk + P)
                A = np.asarray(a[y0:y1, x0:x1, c], float)
                B = np.asarray(b[y0:y1, x0:x1, c], float)
                Lc = linear_ref(B, lifts[c], P)
                corr = A - smooth_bias(A - Lc, B, S)
                hb, wb = min(Bk, H - y), min(Bk, W - x)
                m[y:y + hb, x:x + wb, c] = corr[y - y0:y - y0 + hb, x - x0:x - x0 + wb].astype(np.float32)
    m.flush()
    print('wrote', wr)
