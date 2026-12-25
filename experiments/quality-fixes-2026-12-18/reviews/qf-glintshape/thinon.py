"""LINES THAT CROSS A GLINT: thin.py with other px (on a glint or within 4 px of it) and only lines whose plane is 6 or more from the plane where that px is brightest. REAL thin things (2 to 4 px wide, 12 px or longer) 3 to 14 px from a glint, found in the planes and not in any picture; what each picture keeps of their contrast.
A ridge: the greatest second difference across, over scales 1.0 and 1.6 px, bright or dark, on green; straight along (blurred by 3 px along it). To tell a thing from the rim of a glint's light cone, which wanders outward from plane to plane:
the ridge must stand at the same px in 5 planes in a row (least of the five over .45 of the middle one), and be over 6 spreads of the plane's noise and over 6 % of the light.   WIN=<window> python thin.py [sheet]"""
import os, sys, last6 as l, numpy as np, cv2, json, weave as W, bench, pathlib; from orient import upright, AT; from scipy import ndimage as nd
WI = os.environ['WIN']; w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / WI).wide; n = len(w.planes); X, Y = AT[WI]; near = (W.dist <= 4) & np.pad(np.ones(tuple(q - 120 for q in W.A.shape), bool), 60); AT_ = __import__('orient').grid(np.load(l.H / f'out/{WI}-shape/at.npy')); TH = np.arange(8) * np.pi / 8
def kernel(t, s, along=3.):
    r = 9; y, x = np.mgrid[-r:r + 1, -r:r + 1]; u, v = x * np.cos(t) + y * np.sin(t), -x * np.sin(t) + y * np.cos(t); g = np.exp(-v * v / 2 / s / s) * (1 - v * v / s / s) * np.exp(-u * u / 2 / along / along); g -= g.mean(); return (g / np.abs(g).sum() * 2).astype(np.float32)          # 1: a line that stands 1 over its sides, about
K = [kernel(t, s) for s in (1., 1.6) for t in TH]; NS = np.sqrt(max((k * k).sum() for k in K))
def ridge(v): return np.stack([cv2.filter2D(v, -1, k) for k in K])                    # 16, h, w; signed: + bright, - dark
yy, xx = np.nonzero(near); N = len(yy); print(WI, 'px looked at', N, flush=True)
f = lambda v: np.stack([cv2.filter2D(v, -1, k)[yy, xx] for k in K])
R = np.lib.format.open_memmap(l.H / f'out/{WI}-ridge.npy', 'w+', np.float16, (n, 2, N)); Lp = np.lib.format.open_memmap(l.H / f'out/{WI}-ridgelight.npy', 'w+', np.float32, (n, N)); I = np.lib.format.open_memmap(l.H / f'out/{WI}-ridgeway.npy', 'w+', np.uint8, (n, 2, N))
for q in range(n):
    v = np.ascontiguousarray(w.planes[q][..., 1]).astype(np.float32); a = f(v); L = np.maximum(cv2.GaussianBlur(v, (0, 0), 4)[yy, xx], 5); Lp[q] = L
    for i, b in enumerate((a, -a)): R[q, i] = np.clip(b.max(0), -6e4, 6e4); I[q, i] = b.argmax(0)
print('planes read', flush=True); out = []
for i in (0, 1):
    best = np.zeros(N); at = np.zeros(N, int); C = 40000
    for o in range(0, N, C):
        a = R[:, i, o:o + C].astype(np.float32); five = np.full_like(a, -9); five[2:-2] = np.minimum.reduce([a[j:n - 4 + j] for j in range(5)]); ok = (five > .45 * a) & (a > 6 * NS * np.sqrt(1.8 + .4 * Lp[:, o:o + C])) & (a > .06 * Lp[:, o:o + C]); rel = np.where(ok, a / np.sqrt(Lp[:, o:o + C]), 0); at[o:o + C] = rel.argmax(0); best[o:o + C] = rel.max(0)
    P = np.zeros(W.A.shape, np.float32); P[yy, xx] = best; Q = np.zeros(W.A.shape, int); Q[yy, xx] = at; way = np.zeros(W.A.shape, int); way[yy, xx] = I[at, i, np.arange(N)]
    # crest only: greatest in 3 px across; joined where neighbours name planes within 3
    crest = (P > 0) & (P >= cv2.dilate(P, np.ones((3, 3), np.uint8)) * .8); lab, k = nd.label(crest, np.ones((3, 3))); box = nd.find_objects(lab)
    for j, b in enumerate(box, 1):
        g = lab[b] == j
        if max(g.shape) < 12 or g.sum() < 12: continue
        ii, jj = np.nonzero(lab == j) if False else (np.nonzero(g)[0] + b[0].start, np.nonzero(g)[1] + b[1].start); p = int(np.median(Q[ii, jj])); s = np.abs(Q[ii, jj] - p) <= 3
        if s.mean() < .7 or abs(np.median(AT_[ii, jj]) - p) < 6: continue
        out.append(dict(sign=1 - 2 * i, plane=p, px=[(int(a), int(b_)) for a, b_ in zip(ii[s], jj[s])], way=[int(c) for c in way[ii[s], jj[s]]]))
print('things', len(out), 'bright', sum(o['sign'] > 0 for o in out)); json.dump(out, open(l.H / f'out/{WI}-thinon.json', 'w'))
