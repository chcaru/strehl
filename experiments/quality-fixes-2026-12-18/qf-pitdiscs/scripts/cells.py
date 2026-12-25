"""Over all judged cells of 48 px: how much of the grain that the cell's two sharp planes share does each picture hold (the review's hold.py, its measure, on my window).
 kept: with the light divided out; held: lost in the plain default (kept < 0.7), and now grain over 0.7 in DN at r over 0.8 with foreign light in at most 2 % of the px. Then small things: spots that the baseline has and the picture has not, and the mirror."""
import sys, numpy as np, cv2, replay as r
from foreign import G, band, cut, C
def prepare():
    w = r.window(); z = np.load(r.G / 'out/foreign.npz'); P = np.kron(z['pair'], np.ones((C, C), int)); A, B = (np.zeros((2592, 2592), np.float32) for _ in range(2)); low = np.full((2592, 2592), 1e9, np.float32)
    for k in range(131):
        near = np.abs(P - k) <= 8
        if near.any(): v = w.planes[k][..., 1].copy(); A[P == k], B[P == k - 1] = v[P == k], v[P == k - 1]; v = G(v, 1.5); low[near] = np.minimum(low[near], v[near])
    np.savez(r.G / 'out/pairs.npz', A=A, B=B, low=low)
if not (r.G / 'out/pairs.npz').exists(): prepare()
z, p = np.load(r.G / 'out/foreign.npz'), np.load(r.G / 'out/pairs.npz'); A, B, top, ok = p['A'], p['B'], z['top'], z['ok']; low = p['low']
a, b = band(A), band(B); l3 = G(A, 3); med = np.median(l3.reshape(54, C, 54, C), (1, 3)).astype(np.float32); big = lambda v: np.kron(v, np.ones((C, C), v.dtype))
mask = (cv2.dilate((l3 > 2 * big(med)).astype(np.uint8), np.ones((9, 9), np.uint8)) == 0).astype(np.float32); share = cut(mask); ok = ok & (share > 500 / C ** 2)
mc = lambda v: cut(v * mask) / np.maximum(share, 1e-3); cm = lambda p, q: mc(p * q) - mc(p) * mc(q); base = cm(a, b)
al, bl = a / np.maximum(G(A, 3), 1), b / np.maximum(G(B, 3), 1); cov = lambda p, q: cut(p * q) - cut(p) * cut(q)
def kept(v): x = band(v) / np.maximum(G(v, 3), 1); return (cov(x, al) + cov(x, bl)) / 2 / np.maximum(cov(al, bl), 1e-12)
g = lambda n: np.load(r.G / f'out/{n}.npy', mmap_mode='r')[..., 1].astype(np.float32)
plain, rule = g('my-plain'), g('my-rule'); lost = ok & (kept(plain) < .7); kr = kept(rule)
print('judged cells', ok.sum(), 'lost in the plain default', lost.sum())
for n in ['my-plain', 'my-rule'] + sys.argv[1:]:
    v = g(n); d = band(v); s = (cm(d, a) + cm(d, b)) / 2; gg, rr = s / np.maximum(base, 1e-9), s / np.sqrt(np.maximum(cm(d, d) * base, 1e-12)); x = G(v, 1.5)
    fo = cut((x > np.maximum(1.2 * top, top + 3)).astype(np.float32)); dk = cut((x < np.minimum(low / 1.2, low - 3)).astype(np.float32)); k = kept(v); h = (gg > .7) & (rr > .8) & lost & (fo <= .02); off = np.abs(cut(v) / np.maximum(cut(A), 1) - 1)
    print('%-9s held %3d of the lost | kept against the baseline by over 0.1: better %3d, worse %3d | foreign %.2f %%, too dark %.2f %% | light off the plane by over 10 %% in %.3f of the cells | alike, median %.3f' % (n, h.sum(), (k - kr > .1)[ok].sum(), (k - kr < -.1)[ok].sum(), 100 * fo[ok].mean(), 100 * dk[ok].mean(), (off > .1)[ok].mean(), np.median(rr[ok])))
    if n not in ('my-plain', 'my-rule'): print('    worst cells (x, y, kept before, after, sharp plane):', [(3072 + int(j) * C + 24, 2560 + int(i) * C + 24, round(float(kr[i, j]), 2), round(float(k[i, j]), 2), int(z['pair'][i, j])) for i, j in sorted(np.argwhere(ok & (k - kr < -.1)), key=lambda q: k[tuple(q)] - kr[tuple(q)])[:12]])
def things(have, miss, name):
    """Spots: a local top of a 1 px blur over its 4 px surround by 8 noise spreads (bright), or under it (dark)."""
    for sign, word in ((1, 'bright'), (-1, 'dark')):
        q = sign * (G(have, 1) - G(have, 4)); t = (q == cv2.dilate(q, np.ones((7, 7)))) & (q > 3 * np.sqrt(1.8 + .4 * np.maximum(G(have, 4), 0))) & big(ok.astype(np.uint8)).astype(bool); u = sign * (G(miss, 1) - G(miss, 4)); u = cv2.dilate(u, np.ones((3, 3)))
        ref = sign * (G(A, 1) - G(A, 4)); real = t & (cv2.dilate(ref, np.ones((3, 3))) > .5 * q)
        print('    %s, %s: %d spots that the sharp plane has too; lost over a tenth %.1f %%, over half %.2f %%' % (name, word, real.sum(), 100 * (u < .9 * q)[real].mean(), 100 * (u < .5 * q)[real].mean()))
for n in sys.argv[1:]: v = g(n); print(n); things(rule, v, 'things of the baseline, in the cure'); things(v, rule, 'things of the cure, in the baseline')
