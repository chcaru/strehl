# python e14-same-metric.py <scratch: hl/ cube, glints.npz, <depth>.npz from e14-glint-depth.py> [depth npz name]
"""Control for the E14 offset (generalised from opportunities-impl-2026-12-05/analysis/e14-same-metric.py:
the base step is read from the base cache instead of assumed 6 units, and the depth npz is named).

Locate each glint by the same fine-band contrast measure used for the body (Gaussian 0.7 minus 1.6
on 2x2-binned luma, energy over mean squared), on its core in the short frames, instead of by its
smallest size. If glint-by-energy minus body-by-energy is near zero, a size-based offset was the two
criteria disagreeing, not the glint's depth.

Also writes <E>/same-metric.npz (per confident glint: offset by size, offset by energy, in planes)
for the size-dependence and null comparison in e14-summary.py.
"""
import json, pathlib, sys
import numpy as np
from scipy import ndimage
E = pathlib.Path(sys.argv[1])
dname = sys.argv[2] if len(sys.argv) > 2 else 'e14-depth-wide.npz'
hm = json.loads((E / 'hl/meta.json').read_text())
bm = json.loads((E / 'base/meta.json').read_text())
hc = np.load(E / 'hl/cube.npy', mmap_mode='r')
black = hm['black'][0]
g = np.load(E / 'glints.npz')
d = np.load(E / dname)
ok = d['okb']
idx = d['idx'][ok]
zb, zg = d['zb'][ok], d['zg'][ok]
pos = g['pos'][idx]
frame = g['frame'][idx]
offs = g['offsets']
hfocus = np.array([f['focus'] for f in hm['frames']], np.float64)
bstep = float(np.median(np.diff([f['focus'] for f in bm['frames']])))
O, W = len(offs), 12
e = np.full((len(idx), O), np.nan)
for t in range(len(idx)):
    for o, off in enumerate(offs):
        j = frame[t] + off
        if not 0 <= j < len(hfocus) or not np.isfinite(pos[t, o]).all():
            continue
        y, x = (int(round(v)) for v in pos[t, o])
        y0, x0 = y - W - (y - W) % 2, x - W - (x - W) % 2
        if y0 < 0 or x0 < 0:
            continue
        f = np.asarray(hc[j, y0:y0 + 2 * W, x0:x0 + 2 * W]).astype(np.float32) - black
        if f.shape != (2 * W, 2 * W):
            continue
        f = f.reshape(W, 2, W, 2).sum((1, 3))
        b = ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)
        e[t, o] = float((b ** 2).mean() / max(f.mean(), 1) ** 2)
K = (O - 1) // 2
sm = np.where(np.isfinite(e), e, 0)
i = np.argmax(sm, 1)
inner = (i > 0) & (i < O - 1)
a, c_, b_ = (np.log(np.maximum(sm[np.arange(len(i)), np.clip(i + k, 0, O - 1)], 1e-12)) for k in (-1, 1, 0))
den = a - 2 * b_ + c_
v = i + np.where(den < 0, 0.5 * (a - c_) / den, 0) - K
step = float(np.median(np.diff(hfocus)))
ze = hfocus[frame] + v * step
good = inner & np.isfinite(ze)


def stat(x):
    x = x[np.isfinite(x)]
    m = float(np.median(x))
    return (f'n {len(x)}, median {m:+.2f} planes, se {1.25 * 1.4826 * np.median(np.abs(x - m)) / np.sqrt(len(x)):.2f}, '
            f'sigma {1.4826 * np.median(np.abs(x - m)):.2f}')


print('base step', bstep, 'units; highlight step', step)
print('glint by size   - body by energy:', stat(((zg - zb) / bstep)[good]))
print('glint by energy - body by energy:', stat(((ze - zb) / bstep)[good]))
print('glint by size   - glint by energy:', stat(((zg - ze) / bstep)[good]))
np.savez(E / 'same-metric.npz', idx=idx, good=good, off_size=(zg - zb) / bstep, off_energy=(ze - zb) / bstep,
         bstep=bstep)
