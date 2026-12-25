"""Real thin lines that run into the glint layer's own mask, found in the shots only.   WIN=<window> python hairs.py
A px is looked at if it is in the engine's mask (its dump, over .5) or within 12 px of it. A line: a ridge (thin.py's 16 kernels, green, bright or dark) that stands at the same px in 5 planes in a row, over 6 spreads
of the noise and 6 % of the light, 12 px or longer, on one plane (3 planes about). Kept if 5 px or more of it are in the mask and its plane is 6 or more from the plane where those px are brightest."""
import os, json, pathlib, numpy as np, cv2, bench, thin_k as t; from orient import AT, grid; from scipy import ndimage as nd
WI = os.environ['WIN']; O = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); D = dict(scarab='gs', dragonfly='dfly', beetle='sternA')[WI]
PL = os.environ.get('PLANT'); w = __import__('plant').planted(PL) if PL else bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / WI).wide; n = len(w.planes); X, Y = AT[WI]; h, wd = w.shape
M = np.memmap(f'G:/strehl-work/qf-glintring/dump/{D}-mask.f32', np.float32, 'r').reshape(-1, json.load(open(f'G:/strehl-work/qf-glintring/dump/{D}.json')).get('width', 4752)); W2 = M.shape[1]
m = np.rot90(np.asarray(M[X // 2:(X + wd) // 2, W2 - (Y + h) // 2:W2 - Y // 2])).repeat(2, 0).repeat(2, 1).copy(); assert m.shape == (h, wd), (m.shape, h, wd); np.save(O / f'{PL or WI}-mask.npy', m)
near = cv2.dilate((m > .5).astype(np.uint8), cv2.getStructuringElement(2, (25, 25))) > 0; near[:60] = near[-60:] = False; near[:, :60] = near[:, -60:] = False
yy, xx = np.nonzero(near); N = len(yy); print(WI, 'mask over a half %.3f; px looked at %d' % ((m > .5).mean(), N), flush=True); NS = np.sqrt(max((k * k).sum() for k in t.K))
def mm(n_, d, s): return np.lib.format.open_memmap(O / f'{PL or WI}-{n_}.npy', 'w+', d, s)
R = mm('ridge', np.float16, (n, 2, N)); L = mm('light', np.float32, (n, N)); I = mm('way', np.uint8, (n, 2, N)); top = np.zeros(N, np.float32); at = np.zeros(N, np.int16)
for q in range(n):
    v = np.ascontiguousarray(w.planes[q][..., 1]).astype(np.float32); hi = np.full(N, -1e9, np.float32); lo = np.full(N, 1e9, np.float32); ih = np.zeros(N, np.uint8); il = np.zeros(N, np.uint8)
    for j, k in enumerate(t.K): a = cv2.filter2D(v, -1, k)[yy, xx]; g = a > hi; hi[g] = a[g]; ih[g] = j; g = a < lo; lo[g] = a[g]; il[g] = j
    R[q, 0] = np.clip(hi, -6e4, 6e4); R[q, 1] = np.clip(-lo, -6e4, 6e4); I[q, 0] = ih; I[q, 1] = il; L[q] = np.maximum(cv2.GaussianBlur(v, (0, 0), 4)[yy, xx], 5); b = cv2.blur(v, (3, 3))[yy, xx]; g = b > top; top[g] = b[g]; at[g] = q
A = np.zeros((h, wd), np.int16); A[yy, xx] = at; out = []; print('planes read', flush=True)
for i in (0, 1):
    best = np.zeros(N, np.float32); pl = np.zeros(N, np.int16); C = 40000
    for o in range(0, N, C):
        a = R[:, i, o:o + C].astype(np.float32); l = np.asarray(L[:, o:o + C]); five = np.full_like(a, -9); five[2:-2] = np.minimum.reduce([a[j:n - 4 + j] for j in range(5)]); ok = (five > .45 * a) & (a > 6 * NS * np.sqrt(1.8 + .4 * l)) & (a > .06 * l); r = np.where(ok, a / np.sqrt(l), 0); pl[o:o + C] = r.argmax(0); best[o:o + C] = r.max(0)
    P = np.zeros((h, wd), np.float32); P[yy, xx] = best; Q = np.zeros((h, wd), np.int16); Q[yy, xx] = pl; way = np.zeros((h, wd), np.uint8); way[yy, xx] = I[:, i][pl, np.arange(N)]
    crest = (P > 0) & (P >= cv2.dilate(P, np.ones((3, 3), np.uint8)) * .8); lab, k = nd.label(crest, np.ones((3, 3)))
    for j, b in enumerate(nd.find_objects(lab), 1):
        g = lab[b] == j
        if max(g.shape) < 12 or g.sum() < 12: continue
        ii, jj = np.nonzero(g); ii = ii + b[0].start; jj = jj + b[1].start; p = int(np.median(Q[ii, jj])); s = np.abs(Q[ii, jj] - p) <= 3
        if s.mean() < .7: continue
        ii, jj = ii[s], jj[s]; inn = m[ii, jj] > .5
        if inn.sum() < 5 or abs(np.median(A[ii[inn], jj[inn]]) - p) < 6: continue
        out.append(dict(sign=1 - 2 * i, plane=p, glint=int(np.median(A[ii[inn], jj[inn]])), px=[(int(a), int(c)) for a, c in zip(ii, jj)], way=[int(c) for c in way[ii, jj]]))
print('lines', len(out), 'bright', sum(o['sign'] > 0 for o in out), flush=True); json.dump(out, open(O / f'{PL or WI}-hairs.json', 'w')); del R, L, I, l, a
for x in ('ridge', 'light', 'way'): os.remove(O / f'{PL or WI}-{x}.npy')
