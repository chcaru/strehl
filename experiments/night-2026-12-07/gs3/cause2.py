# python cause2.py <weight-dump prefix> <master.tiff> <out.json>
"""Radius-resolved version of cause.py: around each compact glint, which frame does each band elect,
as a function of the distance r from the glint's core (plane px)?

If the election draws a defocused disc because the disc's rim wins there, the winner at radius r is
a frame about r / (disc radius per plane) planes from the glint's own frame, so |winner - own|
GROWS with r, and the winner's side is not random (a ring wins on both sides of focus, so this is
on |delta|). At textured, glint-free control points (cause.py's selection) the winner's distance
from the centre's own frame should not grow with r beyond the texture's own depth slope.

Per band k in 0..2 and r in 1..10: median |winner - own| over (glint, angle) samples where the
winner holds at least half the weight, the share beyond 5 frames, and the same for the control.
Glints and control as cause.py (master luminance binned 2 x 2 onto the plane grid).
"""
import json, pathlib, sys
import numpy as np, tifffile
from scipy import ndimage

prefix, master_path, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
dims = json.loads(pathlib.Path(prefix + '-dims.json').read_text())
labels = np.array(dims['labels'])
bands = dims['bands'][:3]


def load(k, suffix, dtype):
    b = bands[k]
    return np.fromfile(f'{prefix}-b{k}-{suffix}', dtype=dtype).reshape(b['h'], b['w'])


arg = [load(k, 'arg.i32', np.int32) for k in range(len(bands))]
conc = [load(k, 'conc.f32', np.float32) for k in range(len(bands))]
frame = [np.where(a >= 0, labels[np.clip(a, 0, None)], -1) for a in arg]
h0, w0 = arg[0].shape
M = tifffile.memmap(master_path)
lum = np.zeros((h0, w0), np.float32)
for y0 in range(0, h0, 256):
    y1 = min(h0, y0 + 256)
    l = np.asarray(M[2 * y0:2 * y1, :2 * w0, :3], np.float32) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    lum[y0:y1] = l.reshape(l.shape[0] // 2, 2, w0, 2).mean((1, 3))
B = 16
bh, bw = h0 // B, w0 // B
med = np.median(lum[:bh * B, :bw * B].reshape(bh, B, bw, B).transpose(0, 2, 1, 3).reshape(bh, bw, -1), -1)
med = ndimage.maximum_filter(med, size=3)
body = np.maximum(ndimage.zoom(med, (h0 / bh, w0 / bw), order=1)[:h0, :w0], 1e-6)
subj = np.median(med[med > np.percentile(med, 60)])
mx = ndimage.maximum_filter(lum, size=13)
core = (lum == mx) & (lum > 8 * body) & (lum > 4 * subj)
ys, xs = np.nonzero(core)
keep = (ys > 40) & (ys < h0 - 40) & (xs > 40) & (xs < w0 - 40)
ys, xs = ys[keep], xs[keep]
far = ndimage.distance_transform_edt(~core) > 24
cand = far & (conc[0] > 0.5) & (lum > body) & (lum < 2 * body) & (lum > 2 * subj)
cy, cx = np.nonzero(cand)
rng = np.random.default_rng(1)
pick = rng.choice(len(cy), size=min(len(cy), max(1000, len(ys))), replace=False)
cy, cx = cy[pick], cx[pick]
ANG = np.linspace(0, 2 * np.pi, 16, endpoint=False)
RADII = list(range(1, 11))


def profile(py, px):
    own = frame[0][py, px]
    ok = own >= 0
    py, px, own = py[ok], px[ok], own[ok]
    res = {}
    for k in range(len(bands)):
        s = 2 ** k
        hk, wk = arg[k].shape
        rows = []
        for r in RADII:
            d_all = []
            for a in ANG:
                qy = np.clip(np.round((py + r * np.sin(a)) / s).astype(int), 0, hk - 1)
                qx = np.clip(np.round((px + r * np.cos(a)) / s).astype(int), 0, wk - 1)
                f = frame[k][qy, qx]
                c = conc[k][qy, qx]
                sel = (f >= 0) & (c >= 0.5)
                d_all.append(np.abs(f[sel] - own[sel]))
            d = np.concatenate(d_all)
            rows.append({'r': r, 'median_abs': float(np.median(d)), 'beyond5': round(float(np.mean(d > 5)), 3),
                         'beyond10': round(float(np.mean(d > 10)), 3), 'n': int(len(d))})
        res[f'band{k}'] = rows
    return res


res = {'glints_n': int(len(ys)), 'control_n': int(len(cy)), 'glints': profile(ys, xs), 'control': profile(cy, cx)}
out.write_text(json.dumps(res, indent=1))
for k in range(len(bands)):
    print(f'band {k}: r | glint median|d| >5 >10 | control median|d| >5 >10')
    for g, c in zip(res['glints'][f'band{k}'], res['control'][f'band{k}']):
        print(f"  {g['r']:2d} | {g['median_abs']:5.1f} {g['beyond5']:.3f} {g['beyond10']:.3f} | "
              f"{c['median_abs']:5.1f} {c['beyond5']:.3f} {c['beyond10']:.3f}")
