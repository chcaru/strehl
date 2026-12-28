import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# truer.py: the kept beetle window. (1) the bench's drawing() on the two masters. (2) cell by cell, form and colour of the two against the sharp shots.
import numpy as np, cv2, types, pathlib, tifffile
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-finish2/scripts'); import bench
from bench import *
J = sys.modules['bench.judge']; W = 'G:/strehl-work/qf-pitcard/whole/'; F = 'G:/strehl-work/'
A = [F + 'finals-2026-12-26/sternocera-b-deep.tiff', F + 'tb-review-finish2/out/new/b.tif']
w = J._window('G:/strehl-work/tb3-window/store3/beetle', (6336, 9504)); w = w.wide; x0, y0 = w.where(0, 0); h, wd = w.shape; c = 40
print('window', x0, y0, wd, h, 'planes', len(w.numbers), flush=True)
S = [J._photograph(pathlib.Path(W + n) / 'master.tiff') for n in ('beetle-unset', 'beetle-cure')]
M = J._matrix([w], types.SimpleNamespace(base=types.SimpleNamespace(S=S[0]), masters=tuple(S)))
st, back = J._steady(w), np.linalg.inv(M.astype(float)).astype(np.float32)
i0, j0 = -(-y0 // c), -(-x0 // c); ny, nx = (y0 + h) // c - i0, (x0 + wd) // c - j0
on = np.s_[i0*c-y0:(i0+ny)*c-y0, j0*c-x0:(j0+nx)*c-x0]; g = lambda a: a[on].reshape(ny, c, nx, c).mean((1, 3)); up = lambda m: m.repeat(c, 0).repeat(c, 1)
best, k_, like = np.full((ny, nx), -1e9, np.float32), np.zeros((ny, nx), int), np.zeros((ny, nx), np.float32); last = None; first = np.zeros((h, wd), np.float32); second = first.copy()
for k in range(len(w.numbers)):
    v = st(J._green(w, k)); b = J._band(v), J._blur(v, .6)
    if last:
        e = g(b[0] * last[0]); q = e > best; best[q] = e[q]; k_[q] = k; like[q] = (e / np.sqrt(np.maximum(g(b[0]**2) * g(last[0]**2), 1e-9)))[q]; m = up(q)
        np.copyto(first[on], last[1][on], where=m); np.copyto(second[on], b[1][on], where=m)
    last = b
real = (best > 9 * J._white()**2) & (like > .7); shot = (first + second) / 2; del first, second, last
rgb = np.zeros((h, wd, 3), np.float32)
for k in np.unique(k_):
    m = up(k_ == k)
    for d in (k - 1, k): rgb[on][m] += .5 * np.asarray(w.planes[int(d)], np.float32)[on][m]

def form(a):                      # likeness of the fine drawing to the shots', a cell: 1 the same form, whatever its strength
    p, q = J._band(a), J._band(shot); return g(p * q) / np.sqrt(np.maximum(g(p * p) * g(q * q), 1e-9))
low = lambda a: np.stack([J._blur(a[..., n], 3) for n in range(3)], -1); sm = low(rgb @ M) * 14848
def hue(a):                       # the colour of light 3 px smooth, against the shots': the mean distance of the three shares, weighted by nothing
    a = low(a); f = 12.; p, q = (a + f) / (a + f).sum(-1, keepdims=True), (sm + f) / (sm + f).sum(-1, keepdims=True); return g(np.abs(p - q).sum(-1))
light = lambda s: np.array(np.rot90(photo_opened(s.master), s.turn)[y0:y0+h, x0:x0+wd], np.float32) * 14848; photo_opened = sys.modules['bench.photograph'].opened
def told(name, p, q, better, who, need):
    d = (q - p) * better; print('   by over .1:', int((d[who] > .1).sum()), 'nearer', int((d[who] < -.1).sum()), 'farther;', end=' '); u = who & np.isfinite(d); print(f'{name}: cells {u.sum()}  newest nearer {int((d[u] > need).sum())}  farther {int((d[u] < -need).sum())}  alike {int((np.abs(d[u]) <= need).sum())}  middle {np.nanmedian(p[u]):.3f} -> {np.nanmedian(q[u]):.3f}', flush=True); return d
L = [light(s) for s in S]; ch = g(np.abs(L[0] - L[1]).max(-1) / (L[0].mean(-1) + 12)); some = ch > .05; print('cells', ny * nx, 'that hold drawing', real.sum(), 'and changed', (real & some).sum())
G = [st((a @ back)[..., 1] / 14848) for a in L]; f = [form(a) for a in G]; dm = told('merges, form, all', *f, 1, real, .02); told('merges, form, changed', *f, 1, real & some, .02)
told('CONTROL newest blurred .7 in place of the newest', f[1], form(st(J._blur((L[1] @ back)[..., 1] / 14848, .7))), 1, real, .02)
u = [hue(a) for a in L]; dc = told('merges, colour, all', *u, -1, real, .01); told('merges, colour, changed', *u, -1, real & some, .01)
told('CONTROL newest with 5 % more red', u[1], hue(L[1] * np.float32([1.05, 1, 1])), -1, real, .01); del L, G
P = []
for n in A:
    with tifffile.TiffFile(n) as t: a = t.asarray(out='memmap')[y0:y0+h, x0:x0+wd].astype(np.float32) / 65535
    P.append(np.sqrt(np.maximum(a[..., 1], 0) ** 2.2) * 100)
f2 = [form(a) for a in P]; dp = told('finished pictures, form, all', *f2, 1, real, .02); told('finished pictures, form, changed', *f2, 1, real & some, .02)
told('CONTROL finished newest blurred .7', f2[1], form(J._blur(P[1], .7)), 1, real, .02)
for name, d in (('form of the finished', dp), ('colour', dc)):
    e = np.where(real, d, 0).ravel(); o = np.argsort(e); s = lambda i: (int((i % nx + j0) * c + 20), int((i // nx + i0) * c + 20), round(float(e[i]), 3)); print(name, 'worst', [s(i) for i in o[:10]], 'best', [s(i) for i in o[::-1][:10]])
del P, rgb, sm, shot
x = [np.array(np.rot90(photo_opened(s.master), s.turn)[y0:y0+h, x0:x0+wd], np.float32) @ back for s in S]
a, b = drawing(w, x[0]), drawing(w, x[1]); print(a); print(b); print(b.back(a))
