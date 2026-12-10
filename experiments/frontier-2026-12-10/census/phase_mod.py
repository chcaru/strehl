"""Census lane: is the gather's sub-pixel phase visible as a modulation of sharpness across the master?

  python phase_mod.py <tag> <stack> [block=32] [offset=0.5]

Per block of the master's green (Hann window, tile mean removed): contrast power in B1 0.06-0.15, B2 0.15-0.30,
B3 0.30-0.50 cycles/px (axis bins left out, as the audit's unit). The block's in-focus plane comes from the depth
map (blocks whose depth cells span more than 1.2 planes or sit on unmeasured cells are skipped); its predicted
source phase is the fractional part of the sensor position of the block centre through the render's own map
(frames.Placer), plus `offset` (the gather lane fitted a half-photosite convention). Folded phase u = distance to
the nearest whole photosite, 0..0.5, per axis. Prints the median of log(B3/B1) and log(B2/B1) by (uy, ux) bin as
ratios to the (0, 0) bin, the Catmull-Rom prediction for the same bins, and the correlation of per-block
log(B3/B1) with the prediction.

Controls: `offset=0.25` and `offset=0` (a wrong phase origin must lower the correlation); a shuffled-phase
placebo (block phases permuted) must read ratios of 1.
How it can be fooled: content differs between bins (the ratio to B1 only partly cancels it; depth and field
position correlate with phase through the map's scale). The placebo bounds that.
"""
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import frames  # noqa: E402

pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
tag, stack = pos[0], pos[1]
B = int(kv.get('block', 32))
off = float(kv.get('offset', 0.5))
P = frames.Placer(tag, stack)
m = tifffile.memmap(str(frames.SCR / 'out' / tag / 'master.tiff'), mode='r')
d = tifffile.imread(str(frames.SCR / 'out' / tag / 'result.depth.tif'))
H, W = m.shape[:2]
fy = np.fft.fftfreq(B)[:, None]
fx = np.fft.rfftfreq(B)[None, :]
fr = np.hypot(fy, fx)
axis = (np.abs(fy) < 1.5 / B) | (np.abs(fx) < 1.5 / B)
bands = [(fr >= lo) & (fr < hi) & ~axis for lo, hi in ((0.06, 0.15), (0.15, 0.30), (0.30, 0.50))]
win = np.hanning(B)[:, None] * np.hanning(B)[None, :]


def cr(t):
    """Catmull-Rom weights at fractional position t -> 4 taps."""
    return np.array([-0.5 * t ** 3 + t ** 2 - 0.5 * t, 1.5 * t ** 3 - 2.5 * t ** 2 + 1, -1.5 * t ** 3 + 2 * t ** 2 + 0.5 * t, 0.5 * t ** 3 - 0.5 * t ** 2])


def cr_power(ty, tx, band):
    f = np.fft.fftfreq(64)
    k = np.arange(-1, 3)
    hy = np.array([np.sum(cr(ty) * np.exp(-2j * np.pi * v * (k - ty))) for v in f])
    hx = np.array([np.sum(cr(tx) * np.exp(-2j * np.pi * v * (k - tx))) for v in f])
    FY, FX = np.meshgrid(f, f, indexing='ij')
    R = np.hypot(FY, FX)
    sel = (R >= band[0]) & (R < band[1])
    return float((np.abs(hy[:, None] * hx[None, :]) ** 2)[sel].mean())


rows = []
lum = np.asarray(m[::16, ::16, 1])
thr = np.percentile(lum, 60)
for y in range(0, H - B + 1, B):
    g = np.asarray(m[y:y + B, :, 1], np.float32)
    for x in range(0, W - B + 1, B):
        cy0, cx0 = y // 16, x // 16
        f = d[0, cy0:cy0 + B // 16, cx0:cx0 + B // 16]
        c = d[1, cy0:cy0 + B // 16, cx0:cx0 + B // 16]
        if c.min() <= 0.5 or f.max() - f.min() > 1.2:
            continue
        t = g[:, x:x + B]
        mu = t.mean()
        if mu < thr:
            continue
        F = np.abs(np.fft.rfft2((t / mu - 1) * win)) ** 2
        p = [float(F[b].sum()) for b in bands]
        if p[0] <= 0:
            continue
        idx = int(round(float(np.median(f))))
        sx, sy = P.to_sensor(idx, np.array([x + B / 2 - 0.5]), np.array([y + B / 2 - 0.5]))
        rows.append((x, y, idx, (sx[0] + off) % 1.0, (sy[0] + off) % 1.0, p[0], p[1], p[2]))
r = np.array(rows)
print(tag, 'blocks', len(r), 'offset', off)
ux = np.minimum(r[:, 3], 1 - r[:, 3])
uy = np.minimum(r[:, 4], 1 - r[:, 4])
l3 = np.log(r[:, 7] / r[:, 5])
l2 = np.log(r[:, 6] / r[:, 5])
edges = [0, 1 / 6, 2 / 6, 0.5001]
pred3 = np.array([[cr_power((edges[i] + edges[i + 1]) / 2, (edges[j] + edges[j + 1]) / 2, (0.30, 0.50)) for j in range(3)] for i in range(3)])
pred2 = np.array([[cr_power((edges[i] + edges[i + 1]) / 2, (edges[j] + edges[j + 1]) / 2, (0.15, 0.30)) for j in range(3)] for i in range(3)])


def table(lv, uy_, ux_):
    out = np.zeros((3, 3))
    for i in range(3):
        for j in range(3):
            s = (uy_ >= edges[i]) & (uy_ < edges[i + 1]) & (ux_ >= edges[j]) & (ux_ < edges[j + 1])
            out[i, j] = np.median(lv[s]) if s.sum() > 20 else np.nan
    return np.exp(out - out[0, 0])


for name, lv, pred in (('B3/B1', l3, pred3), ('B2/B1', l2, pred2)):
    t = table(lv, uy, ux)
    print(name, 'measured power ratio to the (0,0) bin; rows uy 0..0.5, columns ux 0..0.5')
    print(np.round(t, 3))
    print(name, 'Catmull-Rom prediction')
    print(np.round(pred / pred[0, 0], 3))
predb = np.array([np.log(cr_power(a, b, (0.30, 0.50))) for a, b in zip(np.round(uy, 2), np.round(ux, 2))])
print('correlation of per-block log(B3/B1) with the prediction: %.3f' % np.corrcoef(l3, predb)[0, 1])
rng = np.random.default_rng(1)
perm = rng.permutation(len(r))
t = table(l3, uy[perm], ux[perm])
print('placebo (phases shuffled) B3/B1:')
print(np.round(t, 3))
print('placebo correlation: %.3f' % np.corrcoef(l3, predb[perm])[0, 1])
sd = np.std(l3)
print('per-block sd of log(B3/B1): %.3f; modulation amplitude (best fit slope x prediction sd): %.3f' % (sd, np.polyfit(predb, l3, 1)[0] * np.std(predb)))
