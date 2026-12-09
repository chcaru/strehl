"""Contour banding in smooth areas: 8-bit desktop codes vs 10-bit PQ export vs dithered 8-bit.

python banding.py <dump-dir> <out.json>

Smooth area: subject or ground pixels whose float display value (green, sRGB code units) has
a local gradient below 0.5 code/px and fine noise below 0.5 code rms, so quantisation cannot be
self-dithered. Tread = run of one code along a row inside the smooth area (BUILD-OUTPUT 7.4:
tread width, not dL*, is the discriminating variable; ~3 px invisible, ~8 px visible).
Arms: D8 the desktop's codes (round, no dither); D8d the same float with TPDF dither (control,
must shorten treads); H10 the HDR export's 10-bit PQ green code from dev.f32 (rounding only;
AV1 at q1 adds < 0.4 code rms, export_cmp.py).
Controls: a noise-free ramp of 1 code / 10 px must give treads near 10; with 0.6-code noise
treads must fall to about 1-2.
"""
import sys, json, pathlib
import numpy as np
from scipy import ndimage as ndi
import fa

def treads(codes, mask, step=8):
    runs = []
    for y in range(0, codes.shape[0], step):
        v = np.where(mask[y], codes[y].astype(np.int64), -1)
        ch = np.flatnonzero(np.diff(v) != 0) + 1
        st, en = np.r_[0, ch], np.r_[ch, len(v)]
        for s0, e0 in zip(st, en):
            if v[s0] >= 0 and e0 - s0 < codes.shape[1]:
                runs.append(e0 - s0)
    r = np.array(runs) if runs else np.array([0])
    w = r.astype(np.float64)
    return {'mean': float(r.mean()), 'px_weighted_mean': float((w * w).sum() / w.sum()),
            'frac_px_in_ge8': float(w[r >= 8].sum() / w.sum()), 'n': int(r.size)}

rng = np.random.default_rng(3)
if sys.argv[1] == 'controls':
    x = np.tile(np.arange(2000) / 10.0, (64, 1)) + 20
    m = np.ones_like(x, bool)
    out = {'ramp_clean': treads(np.round(x), m, 1),
           'ramp_noise0.6': treads(np.round(x + rng.normal(0, 0.6, x.shape)), m, 1),
           'ramp_tpdf': treads(np.round(x + rng.uniform(-.5, .5, x.shape) + rng.uniform(-.5, .5, x.shape)), m, 1)}
    print(json.dumps(out, indent=1)); sys.exit()
d = pathlib.Path(sys.argv[1])
meta = json.loads((d / 'meta.json').read_text())
W, H = meta['width'], meta['height']
disp = np.memmap(d / 'disp.f32', dtype=np.float32, mode='r').reshape(H, W, 3)
dev = np.memmap(d / 'dev.f32', dtype=np.float32, mode='r').reshape(H, W, 3)
res = {}
acc = {k: [] for k in ['D8', 'D8d', 'H10']}
masks_px = 0
for y0 in range(0, H, 512):
    g = np.asarray(disp[y0:y0 + 512, :, 1], np.float32) * 255
    sm = ndi.gaussian_filter(g, 3)
    grad = np.hypot(*np.gradient(sm))
    noise = np.sqrt(ndi.uniform_filter((g - ndi.gaussian_filter(g, 1.5)) ** 2, 15))
    mask = (grad < 0.5) & (noise < 0.5) & (sm > 2.0)
    masks_px += int(mask.sum())
    c8 = np.floor(g + 0.5)
    c8d = np.floor(g + rng.uniform(-.5, .5, g.shape) + rng.uniform(-.5, .5, g.shape) + 0.5)
    nits = (np.asarray(dev[y0:y0 + 512], np.float32) @ fa.M709_2020.T)[..., 1] * 203
    c10 = np.round(fa.pq_encode(np.clip(nits, 0, 1000)) * 1023)
    for k, c in [('D8', c8), ('D8d', c8d), ('H10', c10)]:
        acc[k].append(treads(c, mask))
for k, rows in acc.items():
    n = sum(r['n'] for r in rows)
    res[k] = {'tread_mean': sum(r['mean'] * r['n'] for r in rows) / max(n, 1),
              'frac_px_in_tread_ge8': sum(r['frac_px_in_ge8'] * r['n'] for r in rows) / max(n, 1)}
res['smooth_mask_frac'] = masks_px / (W * H)
pathlib.Path(sys.argv[2]).write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
