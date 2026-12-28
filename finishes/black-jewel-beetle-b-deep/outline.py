"""The outline of the finished beetle (mends 4 and 8). Writes alpha.npy, 8 bit, full size, what grade.py lays over the picture; alpha-own.npy, the same, for the look: after
it alpha.npy may be held to the chosen outline; cut.npy, what the hand cut; and alpha-same.npy, where the old rule stands.

It starts from the old rule (grade.alpha, and the hand's marks) and changes two things.
Mend 4, things at the outline are whole. The old rule let a thing outside the mask in by its light over a blur of 9 px, so only its thin parts, and only
within 24 px of the mask; and the hand's strokes went through things. Now a thing that the old rule touched is followed by its own light to its end. What
the hand marked as dust goes as a whole or, where that is not dust but a hair or flake (hand.py, WHOLE), stays as a whole.
Mend 8, a soft glow ends softly. Where the mask cuts through light that has no edge there, the cut follows the light down to the ground instead."""
import json
import cv2, numpy as np
from place import D
from grade import alpha, haze, norm, share, ss, g, disc, H0, W0
from hand import SHOWPIECE_DEEP, G, GP, DEEP_GP, GONE
from marks import shape, cuts
PALE = .22
_n = [0]
ss_ = ss
def rows(f, *x):
    """f on strips of whole-frame arrays, into the first"""
    for y in range(0, H0, 528): i = np.s_[y:y + 528]; x[0][i] = f(*(v[i] for v in x))
    return x[0]
def ss(x, a, b):
    if x.size < 2e7: return ss_(x, a, b)
    o = np.empty(x.shape, np.float32)
    for y in range(0, len(x), 528): o[y:y + 528] = ss_(x[y:y + 528], a, b)
    return o
def byrow(th, lim, a, b, k):
    for y in range(0, H0, 528): i = np.s_[y:y + 528]; k[i] = ss(th[i] / lim[i], a, b) * k[i]
    return k
def big(x=None, dtype=np.float32):
    """a whole-frame array that lies in a file, so that the script stays under its limit of memory; no number changes"""
    _n[0] += 1; o = np.memmap(D + 'big-%02d.tmp' % _n[0], dtype if x is None else x.dtype, 'w+', shape=(H0, W0)); o[:] = 0 if x is None else x; return o
cv2.setNumThreads(4); DN = 14848.
count_ = np.bincount
def bincount(x, w=None, minlength=0):
    """np.bincount in pieces, for it makes 64 bit copies of its whole input; the counts are the same, for the weights here are whole numbers"""
    if x.size < 8e6: return count_(x, w, minlength)
    n = max(minlength, int(x.max()) + 1); o = np.zeros(n, np.float64 if w is not None else np.int64)
    for i in range(0, x.size, 1 << 21): o += count_(x[i:i + (1 << 21)], None if w is None else w[i:i + (1 << 21)], n)
    return o
np.bincount = bincount
soft_ = lambda m: (np.clip(g(m.astype(np.float32), 1.5) * 1.6, 0, 1) * 255).astype(np.uint8)
M = np.load(D + 'clean-deep.npy', mmap_mode='r'); m = np.load(D + 'mask4.npy').astype(np.float32); p = SHOWPIECE_DEEP['num']
a0, s, fine, red = big(), big(), big(), big()
for y in range(0, H0, 1056):
    A, B = max(y - 48, 0), min(y + 1104, H0); c = np.asarray(M[A:B]).astype(np.float32) * DN; i = np.s_[y - A:y - A + min(1056, H0 - y)]; o = np.s_[y:min(y + 1056, H0)]
    n = norm(haze(c, share(p, np.arange(A, B)))); a0[o] = alpha(m, n, 0, A, W0, B - A)[i]; s[o] = g(n, .8)[i]; red[o] = g(np.clip(c[..., 0], -5, 300), 3)[i]
    n = np.minimum(n, 400); fine[o] = np.abs(g(n, 1.5) - g(n, 5))[i]
q = lambda x: cv2.resize(x, (W0 // 4, H0 // 4), interpolation=cv2.INTER_AREA); U = lambda x: cv2.resize(x.astype(np.float32), (W0, H0), interpolation=cv2.INTER_LINEAR)
core = U(g(cv2.erode(m, disc(1)), 1.)) > .5; near = cv2.dilate((m > .5).astype(np.uint8), disc(75)); body = m > .5

# ---- mend 4
bg = big(U(g(cv2.morphologyEx(np.minimum(q(s), 400), cv2.MORPH_OPEN, disc(13)), 2))); th = big(np.subtract(s, bg, out=big())); peak = big(g(cv2.dilate(np.minimum(th, 1000), disc(6)), 3)); lim = big(np.maximum(5, .2 * peak))
lit = ((th > lim) & (cv2.resize(near, (W0, H0), interpolation=0) > 0)).astype(np.uint8)
gone = np.zeros((H0, W0), np.uint8); halo = big()
for ks, box, skin in GONE:                                                                         # one thing of dust: all that is as light as it and joined to the hand's strokes, within BOX px of them
    q_ = np.zeros((H0, W0), np.uint8)
    for k in ks: x, y, h = shape('s', G[k]); q_[y:y + h.shape[0], x:x + h.shape[1]] |= h
    ys, xs = np.nonzero(q_); BOX = 70; w = np.s_[max(ys.min() - BOX, 0):ys.max() + BOX, max(xs.min() - BOX, 0):xs.max() + BOX]; v = np.asarray(M[w]).astype(np.float32) * DN; v = np.stack([g(v[..., i], 1.2) for i in range(3)], -1)
    own = ((v.min(-1) > PALE * v.max(-1)) & (th[w] > np.maximum(8, .12 * np.percentile(th[w][(q_[w] > 0)], 90)))).astype(np.uint8); own = cv2.morphologyEx(own, cv2.MORPH_CLOSE, disc(3)); own = cv2.morphologyEx(own, cv2.MORPH_OPEN, disc(1))
    if box: a_, b_, c_, d_ = box; z_ = np.zeros((H0, W0), np.uint8); z_[b_:d_, a_:c_] = 1; own = (own if not skin else cv2.morphologyEx((th[w] > .12 * np.percentile(th[w][q_[w] > 0], 90)).astype(np.uint8), cv2.MORPH_CLOSE, disc(4))) & z_[w]; q_ &= z_
    n, lab, st, _ = cv2.connectedComponentsWithStats(own | (q_[w] & (lit[w])), connectivity=8); k = np.bincount(lab.ravel(), q_[w].ravel(), n) > 25; k[0] = False; print('dust', k.sum(), 'pieces', st[k, 4].tolist()); gone[w] |= k[lab].astype(np.uint8)
    if skin: k_ = np.zeros((H0, W0), np.float32); k_[b_ - 6:d_ + 18, a_ - 18:c_ - 6] = 1; halo[w] = g(cv2.dilate(k[lab].astype(np.uint8), disc(14)).astype(np.float32) * k_[w], 2)       # its glow on the ground side; the skin side keeps its own light
del bg, peak; out = lit & ~core; n, lab, st, _ = cv2.connectedComponentsWithStats(out, connectivity=8); L = lab.ravel()
seed = np.bincount(L, ((a0 > .3) & ~core).ravel(), n); sharp = np.zeros(n, np.float32); idx = out > 0; np.maximum.at(sharp, lab[idx], fine[idx]); away = np.bincount(L, gone.ravel(), n) > 12
ok = (seed > 12) & (sharp > 4) & (st[:, 4] < 20000); ok[0] = False; kept = (ok & ~away)[lab].astype(np.uint8)
t = big(byrow(th, lim, .75, 1.7, np.clip(g(cv2.dilate(kept, disc(2)).astype(np.float32), 1.) * 1.2, 0, 1)))
a = big(ss(U(g(cv2.erode(m, disc(1)), 1.)), .35, .8)); rows(np.maximum, a, t)
print('things outside the mask: %d kept whole, %d px of them were black before; %d go as a whole' % ((ok & ~away).sum(), (kept & (a0 < .1)).sum(), (ok & away).sum()))

# ---- mend 8: soft = light without structure; a cut is wrong where the light 8 px outside the mask is still over half of that 8 px inside
del lab, L, out, idx, seed, kept; r4, f4 = q(red), cv2.resize(fine, (W0 // 4, H0 // 4), interpolation=cv2.INTER_AREA); f4 = g(cv2.dilate(f4, disc(1)), 1.5); soft = (f4 < .12 * np.maximum(r4, 0) + 1.5)
inn, outn = cv2.erode(r4, disc(2)), None
rim = cv2.dilate(body.astype(np.uint8), disc(1)) - cv2.erode(body.astype(np.uint8), disc(1)); sd = cv2.distanceTransform(body.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform(1 - body.astype(np.uint8), cv2.DIST_L2, 5); gx, gy = cv2.Sobel(g(sd, 2), cv2.CV_32F, 1, 0), cv2.Sobel(g(sd, 2), cv2.CV_32F, 0, 1); k = np.hypot(gx, gy) + 1e-6; gx, gy = gx / k, gy / k
Y, X = np.mgrid[0:H0 // 4, 0:W0 // 4].astype(np.float32); at = lambda f, d: cv2.remap(f, X + d * gx, Y + d * gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
seeds = ((rim > 0) & soft & (at(r4, -2.) > 5.5) & (at(r4, -2.) > .4 * at(r4, 2.))).astype(np.uint8); seeds = cv2.morphologyEx(seeds, cv2.MORPH_CLOSE, disc(2))
n, lab, st, _ = cv2.connectedComponentsWithStats(seeds, connectivity=8); k = st[:, 4] >= 7; k[0] = False; seeds = k[lab].astype(np.uint8)
zone = (soft & (r4 > 2.5) & (r4 < 80)).astype(np.uint8); zone = cv2.morphologyEx(zone, cv2.MORPH_OPEN, disc(2)) | seeds; reach = seeds.copy()
for _ in range(20): reach = cv2.dilate(reach, disc(1)) & zone
n, lab, st, mid = cv2.connectedComponentsWithStats(reach, connectivity=8); L = lab.ravel(); s_ = np.bincount(L, seeds.ravel(), n)
# a glow of this edge falls away; what is still as light 24 px out as 8 px out is the haze of something else, and the ground stays black there as it was
h_ = at(r4, -2.) / np.maximum(at(r4, 2.), 1); f_ = at(r4, -6.) / np.maximum(at(r4, -2.), 1); q_ = lambda v: np.bincount(L, (v * seeds).ravel(), n) / np.maximum(s_, 1)
h_, f_, i_, o_ = q_(h_), q_(f_), q_(at(r4, 2.)), q_(at(r4, -2.))
ok = (f_ < .7) & (h_ < 1.2); ok[0] = False; reach = ok[lab].astype(np.uint8) & reach; seeds = seeds & reach
for k in range(1, n): print('zone %d,%d  seeds %d  held %.2f  far %.2f  in %.0f out %.0f  %s' % (*(mid[k] * 4), s_[k], h_[k], f_[k], i_[k], o_[k], 'glow' if ok[k] else 'left'))
z = np.clip(g(cv2.dilate(reach, disc(1)).astype(np.float32), 2.), 0, 1); Z = big(U(z))
fade = big(ss(red, 3, 24)); rows(lambda a, Z, f, t: np.where(Z > 0, a * (1 - Z) + np.maximum(f, t) * Z, a), a, Z, fade, t); area = (Z > .5).sum(); del Z, s
cut = np.zeros((H0, W0), np.uint8)
for poly in GP + DEEP_GP: cv2.fillPoly(cut, [np.array(poly, np.int32)], 1)
inn = lit & (cv2.dilate(cut, disc(6)) > 0); n, lab, st, _ = cv2.connectedComponentsWithStats(inn, connectivity=8); L = lab.ravel(); sharp = np.zeros(n, np.float32); idx = inn > 0; np.maximum.at(sharp, lab[idx], fine[idx])
k = (sharp > 8) & (st[:, 4] < 900) & (np.bincount(L, core.ravel(), n) > .3 * st[:, 4]); k[0] = False                # a glint on the animal's own edge stays whole where the hand's polygon ran through it
glint = k[lab].astype(np.uint8); del lab, L, idx, inn, fine; t2 = big(byrow(th, lim, .75, 1.7, np.clip(g(cv2.dilate(glint, disc(2)).astype(np.float32), 1.) * 1.2, 0, 1))); rows(np.maximum, t, t2); del t2, th, lim; far = cv2.distanceTransform(1 - (core & (cut == 0) & (a0 > .5)).astype(np.uint8), cv2.DIST_L2, 5); far = big(far)
rows(lambda a, c, f, t: np.where(c > 0, a * (1 - ss_(f, 0, 26) * (1 - t)), a), a, cut, far, t); rows(lambda a, c, f, t: np.where(c > 0, np.minimum(a, np.maximum(f, t)), a), a, cut, fade, t)       # and its border is no longer a cut through light
rows(lambda a, h: a * (1 - np.clip(1.3 * h, 0, 1)), a, halo)
gs = g(cv2.dilate(gone, disc(3)).astype(np.float32), 1.2); rows(lambda a, g_: a * (1 - np.clip(g_ * 1.2, 0, 1)), a, gs)
by = lambda f, *x: np.concatenate([f(*(v[y:y + 528] for v in x)) for y in range(0, H0, 528)])
cut = [np.zeros((H0, W0), np.uint8) for _ in '12']                                                  # what the hand cut in the first round and in the second, each with its soft edge
for m_, polys in zip(cut, (GP, DEEP_GP)):
    for q in polys: cv2.fillPoly(m_, [np.array(q, np.int32)], 1)
for v in G: x, y, h = shape('s', v); cut[0][y:y + h.shape[0], x:x + h.shape[1]] |= h
cut = np.maximum(*(soft_(m_) for m_ in cut)); np.save(D + 'cut.npy', cut)
np.save(D + 'alpha-same.npy', by(lambda a, o, c: np.abs(a - o * (1 - c / np.float32(255))) < .02, a, a0, cut)); a = by(lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), a); np.save(D + 'alpha.npy', a); np.save(D + 'alpha-own.npy', a)
json.dump({n: {'at': at, 'box': box} for n, at, box in cuts()[0]}, open(D + 'cuts.json', 'w'))
print('glow: %d px of soft cut along the outline, zone %d px' % (seeds.sum() * 4, area))
