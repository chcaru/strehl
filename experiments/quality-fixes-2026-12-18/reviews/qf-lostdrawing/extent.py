"""D, my way.  python -B extent.py <subject>
Fixed before any figure was seen. Cells of 40 px, grid begun 13 px in, middle 500 px or more inside the cut. Green, blur 0.8 less blur 2.5 px, divided by
the root of (1.8 + 0.4 x the cell pair's own smooth light), so noise is alike everywhere. A plane's drawing is what it SHARES with the next plane (mean product),
so grain gives nought. REAL: at the best pair the shared part is over 3 times the band's noise, likeness 0.7 or more, and 10 planes before and behind the
shared spread is under half. KEPT = slope of a picture on the mean of the pair, over the pair's own (their product). Controls: the pair blurred 1.5 and 3 px; the next cell's
picture; the same tests with the best pair and 12 round it taken out."""
from lib import *
n = sys.argv[1]; Z, G0, IN = 40, 13, 500
x0, y0, WW, HH = frame(n); ny, nx = (HH - G0) // Z, (WW - G0) // Z
cells = lambda a: a[G0:G0 + ny * Z, G0:G0 + nx * Z].reshape(ny, Z, nx, Z).swapaxes(1, 2).reshape(ny, nx, -1)
gb = lambda a, s: cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE)
band = lambda g: gb(g, .8) - gb(g, 2.5)
r = np.random.default_rng(3).standard_normal((512, 512)).astype('f4'); LEFT = float(band(r)[40:-40, 40:-40].std())
cx, cy = np.meshgrid(G0 + np.arange(nx) * Z + Z // 2, G0 + np.arange(ny) * Z + Z // 2)
inside = np.minimum.reduce([cx, cy, WW - cx, HH - cy]) >= IN
N = len(numbers(n)); E = np.zeros((N - 1, ny, nx), 'f4'); C = E.copy(); LI = np.zeros((N, ny, nx), 'f4')
best = np.full((ny, nx), -1.); pa = np.zeros((ny, nx, Z * Z), 'f4'); pb = pa.copy(); lit = pa.copy(); last = None
for k in range(N):
    g = plane(n, k, (1,))[..., 0]; b = cells(band(g)); s = cells(gb(g, 3.)); LI[k] = np.median(cells(g), -1)
    if last is not None:
        l = 1.8 + .4 * np.maximum((s + ls) / 2, 0); e = (b * last / l).mean(-1); E[k - 1] = e
        C[k - 1] = e / np.sqrt((b * b / l).mean(-1) * (last * last / l).mean(-1) + 1e-9)
        m = e > best; best[m] = e[m]; pa[m], pb[m], lit[m] = last[m], b[m], l[m]
    last, ls = b, s
def judge(E, taken=None):
    e = E.copy(); k = np.arange(N - 1)[:, None, None]
    if taken is not None: e[np.abs(k - taken) <= 12] = 0
    q = e.argmax(0); at = lambda A, d: np.where((q + d >= 0) & (q + d < N - 1), np.take_along_axis(A, np.clip(q + d, 0, N - 2)[None], 0)[0], 0)
    top = np.sqrt(np.maximum(at(e, 0), 0)); f = lambda d: np.sqrt(np.maximum(at(e, d), 0)) < .5 * top
    strong = (top > 3 * LEFT) & (at(C, 0) >= .7); return q, strong & f(-10) & f(10), strong, top / LEFT
q, real, strong, top = judge(E); _, fooled, _, _ = judge(E, q)
pr = (pa * pb / lit).sum(-1)
def kept(b): return ((b * (pa + pb) / 2) / lit).sum(-1) / np.maximum(pr, 1e-9)
def alike(b): m = (pa + pb) / 2; return ((b * m) / lit).sum(-1) / np.sqrt(((b * b) / lit).sum(-1) * ((m * m) / lit).sum(-1) + 1e-9)
def full(a): o = np.zeros((HH, WW), 'f4'); o[OFF:OFF + a.shape[0], OFF:OFF + a.shape[1]] = a; return o
R = real & inside; T = strong & inside
print('%s: %d cells inside, REAL %d (%.0f %%), strong at any depth %d; taken-out control passes %d (%.1f %%)' % (n, inside.sum(), R.sum(), 100 * R.sum() / inside.sum(), T.sum(), (fooled & inside).sum(), 100 * (fooled & inside).sum() / inside.sum()))
def tell(name, b, base=None):
    k, a = kept(b), alike(b); v = k[R]; o = '  %-14s kept, middle %.2f | under a quarter %.1f %%, under half %.1f %%, under 0.8 %.1f %% | alike, middle %.2f | all strong: under a quarter %.1f %%, under half %.1f %%' % (name, np.median(v), 100 * (v < .25).mean(), 100 * (v < .5).mean(), 100 * (v < .8).mean(), np.median(a[R]), 100 * (k[T] < .25).mean(), 100 * (k[T] < .5).mean())
    if base is not None: l = R & (base < .5); o += ' | of the lost, back over 0.8 and alike 0.8: %.0f %%; newly lost %d' % (100 * ((k >= .8) & (a >= .8))[l].mean(), (R & (base >= .5) & (k < .5)).sum())
    print(o, flush=True); return k, a
m = ((pa + pb) / 2).reshape(ny * nx, Z, Z)
for s in (1.5, 3.): tell('pair, %.1f px' % s, np.stack([gb(v, s) for v in m]).reshape(ny, nx, -1))
bt = cells(band(full(arm(n, 'today')[..., 1]))); kt, at_ = tell('today', bt); tell('next cell', np.roll(bt, 1, 1))
save = dict(q=q, real=real, strong=strong, inside=inside, top=top, x=cx + x0, y=cy + y0, today=kt, today_alike=at_, light=LI)
for a in (('haze', 'haze from 1', 'pits', 'per level') if len(sys.argv) < 3 else sys.argv[2:]): save[slug(a)], save[slug(a) + '_alike'] = tell(a, cells(band(full(arm(n, a)[..., 1]))), kt)
low = cells((full(arm(n, 'today')[..., 1]) <= full(np.load(L / n / 'low.npy', mmap_mode='r')[..., 1])).astype('f4')).mean(-1); save['low'] = low
l = R & (kt < .5); print('  at the least of all planes at 0.9 of a cell: %.0f %% of the lost, %.0f %% of the rest' % (100 * (low[l] >= .9).mean(), 100 * (low[R & ~l] >= .9).mean()))
np.savez(OUT / n / ('extent.npz' if len(sys.argv) < 3 else 'extent-1.npz'), **save)
import psutil; print('  peak GB %.2f' % (psutil.Process().memory_info().peak_pagefile / 2**30))
