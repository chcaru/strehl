"""Offline prototype of the glint-aware gather's selection rule (gather lane, fix round 2 of 2026-12-09).

  python proto.py <master.tiff> [--crop=x,y,w,h] [--seed=1] [--ramps=r0:r1,...]

Proxy only (DERIVED, not a measurement of the pipeline): a linear master's green stands in for an
assembled channel plane (photosite pitch). Every output sample sits at the source pixel plus a random
sub-pixel phase (fx, fy uniform), and is gathered from its 4 x 4 taps with
  cr      Catmull-Rom (Keys a = -1/2)
  k1      Keys a = -1
  g<r0>:<r1>  the glint-aware rule: hi = largest of the 16 taps, lo4 = smallest of the four nearest;
          n = #{i in 0..8 : hi > lo4 * t_i} with t_i geometric from r0 to r1 (bin centres); a = -1 + n / 16
          (n = 8 is Catmull-Rom). lo4 <= 0 (noise at black) gives n = 8.
Per arm: B3 power of the output over the crop's bright tiles relative to cr (the gain the kernel keeps
before restoration, 1.33x for k1 on the butterfly's fold-only master); dark ring px beside glints as
arms.py counts them (glint = cr output >= 0.5 x its 99.99th percentile; ring 1-3 px; dark <= 0.25 x the
cr output's 9 x 9 median); and the share of samples gathered at each a (n histogram).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage

args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = {a[2:].split('=')[0]: a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--')}
mm = tifffile.memmap(args[0])
H, W = mm.shape[:2]
x, y, w, h = map(int, opt.get('crop', f'{W // 4},{H // 4},{W // 2},{H // 2}').split(','))
src = np.asarray(mm[y:y + h, x:x + w, 1], np.float32)
rng = np.random.default_rng(int(opt.get('seed', 1)))
# the assembly's phase field: the coverage scale (0.9932 on the butterfly) drifts the sub-pixel phase
# with a period of about 147 px (gather.md of the first round, section 1); --phase=iid for i.i.d. phases
if opt.get('phase', 'drift') == 'iid':
    fx = rng.random((h - 3, w - 3)).astype(np.float32)
    fy = rng.random((h - 3, w - 3)).astype(np.float32)
else:
    s = 1.0 - float(opt.get('cover', 0.9932))
    jj, ii = np.meshgrid(np.arange(w - 3), np.arange(h - 3))
    fx = np.mod(jj * s + rng.random(), 1.0).astype(np.float32)
    fy = np.mod(ii * s + rng.random(), 1.0).astype(np.float32)
level = opt.get('level', 'lo4')
ramps = [tuple(map(float, r.split(':'))) for r in opt.get('ramps', '3:12,4:16,6:24,8:32').split(',')]


def keys(a, f):
    f2, f3 = f * f, f * f * f
    c = [(a, -2 * a, a, 0.0), (a + 2, -(a + 3), 0.0, 1.0), (-(a + 2), 2 * a + 3, -a, 0.0), (-a, a, 0.0, 0.0)]
    return [((c3 * f3 + c2 * f2) + c1 * f) + c0 for c3, c2, c1, c0 in c]


# taps[dy][dx]: the 4 x 4 neighbourhood of output sample (i, j) at source (i + 1 + fy, j + 1 + fx)
taps = [[src[dy:dy + h - 3, dx:dx + w - 3] for dx in range(4)] for dy in range(4)]
hi = np.max([t for row in taps for t in row], axis=0)
if level == 'lo4':
    lo4 = np.min([taps[1][1], taps[1][2], taps[2][1], taps[2][2]], axis=0)
elif level == 'lo16':
    lo4 = np.min([t for row in taps for t in row], axis=0)
elif level == 'mean4':
    lo4 = np.mean([taps[1][1], taps[1][2], taps[2][1], taps[2][2]], axis=0)
elif level == 'lo12':  # the outer ring's darkest... no: the darkest tap that is not the brightest
    allt = np.sort(np.array([t for row in taps for t in row]), axis=0)
    lo4 = allt[1]


def gather(a):
    wx, wy = keys(a, fx), keys(a, fy)
    acc = np.zeros_like(fx)
    for dy in range(4):
        r = sum(taps[dy][dx] * wx[dx] for dx in range(4))
        acc += r * wy[dy]
    return acc


def nsteps(r0, r1):
    t = (r0 * (r1 / r0) ** ((np.arange(8) + 0.5) / 8)).astype(np.float32)
    return sum((hi > lo4 * ti).astype(np.int32) for ti in t)


out = {'cr': gather(-0.5), 'k1': gather(-1.0)}
ns = {}
for r0, r1 in ramps:
    n = nsteps(r0, r1)
    a = (-1.0 + n / 16.0).astype(np.float32)
    out[f'g{r0:g}:{r1:g}'] = gather(a)
    ns[f'g{r0:g}:{r1:g}'] = n

cr = out['cr']
glint = cr >= 0.5 * np.quantile(cr, 0.9999)
ring = ndimage.binary_dilation(glint, iterations=3) & ~glint
med = ndimage.median_filter(cr, size=9)
# B3 on bright 64 px tiles (the brightest half by mean)
T = 64
fr = np.hypot(np.fft.fftfreq(T)[:, None], np.fft.fftfreq(T)[None, :])
b3 = (fr >= 0.30) & (fr < 0.50)
hann = np.outer(np.hanning(T), np.hanning(T))
tiles = [(i, j) for i in range(0, cr.shape[0] - T, T) for j in range(0, cr.shape[1] - T, T)]
means = np.array([cr[i:i + T, j:j + T].mean() for i, j in tiles])
keep = [t for t, m in zip(tiles, means) if m >= np.median(means)]
dark_tiles = [t for t, m in zip(tiles, means) if m < np.quantile(means, 0.1)]


def b3pow(img, ts):
    p = 0.0
    for i, j in ts:
        t = img[i:i + T, j:j + T]
        p += (np.abs(np.fft.fft2((t - t.mean()) * hann)) ** 2)[b3].sum()
    return p


p0, d0 = b3pow(cr, keep), b3pow(cr, dark_tiles)
print(f'crop {x},{y},{w},{h}: glint px {int(glint.sum())}, ring px {int(ring.sum())}, bright tiles {len(keep)}')
for k, v in out.items():
    dark = int((ring & (v <= 0.25 * med)).sum())
    line = f'  {k:10s} B3 power / cr: bright {b3pow(v, keep) / p0:.3f}  darkest tenth {b3pow(v, dark_tiles) / d0:.3f}  dark ring px {dark}'
    if k in ns:
        n = ns[k]
        bright = np.zeros_like(n, bool)
        for i, j in keep:
            bright[i:i + T, j:j + T] = True
        line += f'  share a=-1 (n=0): all {np.mean(n == 0):.3f} bright {np.mean(n[bright] == 0):.3f}; CR (n=8): {np.mean(n == 8):.3f}; at ring {np.mean(n[ring] == 8):.3f}'
    print(line)
