"""Review qf-review-huekeep: rank 384 px windows (64 px grid) by my own cost measures, decoded files.

usage: python windows.py <pic> <dump prefix> <off.avif> <on.avif>
(a) light on/off, median over the window's above-white pixels (at least 1500 of them): the dimmest;
(b) above-white pixels whitened (Oklab C/L under half of pre's) by `on` and not by off;
(c) the ICtCp intensity drop (x720) summed over the window: the most light lost where it shows.
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-huekeep/scripts')
import col  # noqa: E402

pic, prefix, f_off, f_on = sys.argv[1:5]
idx, rec, flg, meta = col.load_dump(prefix)
W, H, white = meta['width'], meta['height'], meta['white']
A = (idx & 0x80000000) != 0
lin = (idx[A] & 0x7FFFFFFF).astype(np.int64)
ys, xs = lin // W, lin % W
P = rec[A, 0:3].astype(np.float64) @ col.M709_2020.T * white
co, cn = col.decode(f_off), col.decode(f_on)
Lo = col.pq_eotf(co[ys, xs].astype(np.float64) / 1023)
Ln = col.pq_eotf(cn[ys, xs].astype(np.float64) / 1023)
del co, cn
yr = (Ln @ col.Y2020) / np.maximum(Lo @ col.Y2020, 1e-9)
okp = col.oklab2020(P)
cl_pre = np.hypot(okp[:, 1], okp[:, 2]) / np.maximum(okp[:, 0], 1e-9)


def cl(L):
    o = col.oklab2020(L)
    return np.hypot(o[:, 1], o[:, 2]) / np.maximum(o[:, 0], 1e-9)


wo, wn = cl(Lo) / np.maximum(cl_pre, 1e-9) < 0.5, cl(Ln) / np.maximum(cl_pre, 1e-9) < 0.5
newly = wn & ~wo & (cl_pre > 0.08)
dI = 720 * (col.ictcp(Ln)[:, 0] - col.ictcp(Lo)[:, 0])
G = 64
gy, gx = ys // G, xs // G
nby, nbx = H // G + 1, W // G + 1
cell = gy * nbx + gx
cnt = np.bincount(cell, minlength=nby * nbx).reshape(nby, nbx)
new = np.bincount(cell, weights=newly, minlength=nby * nbx).reshape(nby, nbx)
dis = np.bincount(cell, weights=np.minimum(dI, 0), minlength=nby * nbx).reshape(nby, nbx)
k = 384 // G


def boxsum(a):
    c = np.cumsum(np.cumsum(np.pad(a, ((1, 0), (1, 0))), 0), 1)
    return c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]


S_cnt, S_new, S_dis = boxsum(cnt), boxsum(new), boxsum(dis)
print(f'== {pic}: above-white {A.sum()}; whitened by on and not off (coloured) {newly.sum()}; '
      f'ICtCp I drop summed {dis.sum():.0f}')
for name, score in (('most newly whitened', S_new), ('most intensity lost', -S_dis)):
    order = np.argsort(score.ravel())[::-1][:3]
    for o in order:
        wy, wx = np.unravel_index(o, score.shape)
        x0, y0 = wx * G, wy * G
        m = (ys >= y0) & (ys < y0 + 384) & (xs >= x0) & (xs < x0 + 384)
        if m.sum() == 0 or score.ravel()[o] <= 0:
            continue
        print(f'{name}: window ({x0}, {y0}): above-white {m.sum()}, newly whitened {newly[m].sum()}, '
              f'light on/off p5/p50 {np.percentile(yr[m], 5):.2f}/{np.median(yr[m]):.2f}, I drop sum {S_dis[wy, wx]:.0f}')
# dimmest median among windows with enough above-white pixels
best = []
for wy in range(S_cnt.shape[0]):
    for wx in range(S_cnt.shape[1]):
        if S_cnt[wy, wx] >= 1500:
            best.append((wy, wx))
meds = []
for wy, wx in best[::1]:
    pass
# coarse: evaluate on a 128 px stride to limit work
cand = [(wy, wx) for wy, wx in best if wy % 2 == 0 and wx % 2 == 0]
res = []
for wy, wx in cand:
    x0, y0 = wx * G, wy * G
    m = (ys >= y0) & (ys < y0 + 384) & (xs >= x0) & (xs < x0 + 384)
    res.append((np.median(yr[m]), x0, y0, m.sum()))
res.sort()
for r in res[:3]:
    print(f'dimmest median (128 px stride, >= 1500 above-white): window ({r[1]}, {r[2]}): median {r[0]:.3f}, n {r[3]}')
for (x0, y0) in [tuple(map(int, a.split(','))) for a in sys.argv[5:]]:
    m = (ys >= y0) & (ys < y0 + 384) & (xs >= x0) & (xs < x0 + 384)
    print(f'given window ({x0}, {y0}): above-white {m.sum()}, newly whitened {newly[m].sum()}, light on/off p5/p50 '
          f'{np.percentile(yr[m], 5):.2f}/{np.median(yr[m]):.2f}')
