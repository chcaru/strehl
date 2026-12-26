"""Fibres, crumbs and grains off the animal. m/NAME/clean.npy: the master with the holes filled; fill4.npy, fill.png: every filled place.

Each hole is filled with a piece of the picture's own neighbourhood (light in DN, before any tone), chosen by how well its rim fits,
its light eased to the rim. That is NOT what lay under the dust: these places are DRAWN and marked. Hairs of the animal (the two
tufts on the shoulders, the hairs in the pits, the bristles) and scratches stay.

Every place stands in hand.py."""
import cv2, numpy as np
from where import D
from hand import S, C, G, GP, F
DN = 14848.

def g(x, s): return cv2.GaussianBlur(x, (0, 0), s)
def norm(v): return np.maximum(.5 * (v @ np.array([.2126, .7152, .0722], np.float32)) + .5 * v.max(-1), 0)


import json, os; PIN = json.load(open('G:/strehl-work/qf-curefinals/sources.json')) if os.environ['CURE'] == 'new' else []
def heal(m, hole, all_, at=None):
    """hole: (x0, y0, mask) with 30 px of margin round it"""
    x0, y0, h = hole; H, W = h.shape
    ring = (cv2.dilate(h, np.ones((25, 25), np.uint8)) > 0) & (h == 0) & (all_[y0:y0 + H, x0:x0 + W] == 0)
    v = m[y0:y0 + H, x0:x0 + W]; l = np.log2(norm(v) + 3); best = None
    pin = [q for q in PIN if tuple(q[:2]) == at]                                    # the neighbour that the hand saw and kept in the chosen picture; on another merge the search may hit another, not looked at
    for r in (range(max(40, int(min(H, W) * .55)), 330, 14) if not pin else ()):
        for a in np.linspace(0, 2 * np.pi, max(8, int(r / 7)), endpoint=False):
            x, y = x0 + int(r * np.cos(a)), y0 + int(r * np.sin(a))
            if x < 0 or y < 0 or x + W > m.shape[1] or y + H > m.shape[0] or all_[y:y + H, x:x + W][h > 0].any(): continue
            u = m[y:y + H, x:x + W]; q = np.log2(norm(u) + 3); d = q - l
            c = np.abs(d[ring]).mean() + abs(np.median(q[h > 0]) - np.median(l[ring])) + .15 * q[h > 0].std()
            if best is None or c < best[0]: best = (c, x, y)
    if pin: best = (-1., x0 + pin[0][2], y0 + pin[0][3])
    c, x, y = best
    u = m[y:y + H, x:x + W].copy(); q = np.log2(norm(u) + 3)
    w = ring.astype(np.float32); e = g((np.clip(l - q, -1.5, 1.5)) * w, 14) / np.maximum(g(w, 14), 1e-3)
    e = np.clip(e, -1, 1)
    a = np.clip(g((cv2.dilate(h, np.ones((3, 3), np.uint8)) > 0).astype(np.float32), 1.5), 0, 1)[..., None]
    m[y0:y0 + H, x0:x0 + W] = v * (1 - a) + u * np.exp2(e)[..., None] * a
    return x - x0, y - y0, c


M = np.load(D + 'up.npy', mmap_mode='r')
np.save(D + 'clean.npy', M); m = np.load(D + 'clean.npy', mmap_mode='r+')
H, W = m.shape[:2]
holes = []; fill = np.zeros((H, W), np.uint8)
def shape(kind, a):
    if kind == 's': p = np.array(a[0]); pad = a[1] + 34; x0, y0 = p.min(0) - pad; x1, y1 = p.max(0) + pad
    else: x, y, rx, ry = a; x0, y0, x1, y1 = x - rx - 34, y - ry - 34, x + rx + 34, y + ry + 34
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    h = np.zeros((y1 - y0, x1 - x0), np.uint8)
    if kind == 's': cv2.polylines(h, [np.array(a[0], np.int32) - [x0, y0]], False, 1, a[1])
    else: cv2.ellipse(h, (x - x0, y - y0), (rx, ry), 0, 0, 360, 1, -1)
    return x0, y0, h
for s in S: holes.append(shape('s', s))
for c in C: holes.append(shape('c', c))
for x, y, h in holes: fill[y:y + h.shape[0], x:x + h.shape[1]] |= h
for x, y, h in holes:
    b = 340; X0, Y0 = max(x - b, 0), max(y - b, 0)
    t = np.asarray(m[Y0:y + h.shape[0] + b, X0:x + h.shape[1] + b]) * DN
    print((x, y), heal(t, (x - X0, y - Y0, h), fill[Y0:y + h.shape[0] + b, X0:x + h.shape[1] + b], (int(x), int(y))))
    m[Y0:y + h.shape[0] + b, X0:x + h.shape[1] + b] = t / DN
cut = np.zeros((H, W), np.uint8)
for q in GP: cv2.fillPoly(cut, [np.array(q, np.int32)], 1)
fill |= cut
for s in G:
    x, y, h = shape('s', s); cut[y:y + h.shape[0], x:x + h.shape[1]] |= h; fill[y:y + h.shape[0], x:x + h.shape[1]] |= h
k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
import grains, json, os
SEEN = (cv2.imread(D + 'unlike.png', 0) > 0).astype(np.uint8) if os.path.exists(D + 'unlike.png') else np.zeros((H, W), np.uint8)          # covers of the old picture that failed checks.py fill, as seen: checks.py writes them
Q = np.zeros((H, W), np.uint8); Z = Q.copy(); WRONG = Q.copy(); taken = fill.copy(); OLD = []; ROUND = Q.copy()
ALLOW = np.ones((H, W), np.uint8) if os.environ['CURE'] != 'new' else cv2.dilate((cv2.imread('G:/strehl-work/qf-curefinals/data/beetle-base/fill.png', 0) > 0).astype(np.uint8), k(2))      # on another merge a grain is covered only where the chosen picture covers one: a new find was seen by nobody
for p in F:
    p = np.array(p); x0, y0 = p.min(0); x1, y1 = p.max(0)
    v = np.asarray(m[y0:y1, x0:x1]) * DN; z = np.zeros(v.shape[:2], np.uint8); cv2.fillPoly(z, [p.astype(np.int32) - [x0, y0]], 1)
    r = [g(v[..., i], 1) for i in range(3)]; n = g(norm(v), 1)
    top = np.log2(n + 3) - np.log2(cv2.morphologyEx(n, cv2.MORPH_OPEN, k(9)) + 3)
    q = ((r[0] > 1.12 * r[1]) & (r[0] > 1.25 * r[2]) & (n > 25) & (top > .8)).astype(np.uint8) * z
    whole = q | (cv2.dilate(q, k(6)) & ((r[0] > r[1]) & (r[0] > 1.15 * r[2]) & (n > 12) & (top > .4)).astype(np.uint8) * z)          # the whole clump, not only its reddest grains
    q = q * ALLOW[y0:y1, x0:x1]; whole = whole * ALLOW[y0:y1, x0:x1]
    Q[y0:y1, x0:x1] |= whole; Z[y0:y1, x0:x1] |= z; q = cv2.dilate(q, k(3)); w = 1 - q.astype(np.float32)
    l = np.log2(np.maximum(norm(v), 0) + 3)
    base = np.stack([g(np.minimum(v[..., i], 90) * w, 7) for i in range(3)], -1) / np.maximum(g(w, 7), 1e-3)[..., None]
    new = base.copy(); round_ = np.zeros_like(q); open_ = q > 0                                               # the first clean place near by lends its skin, at the light of this place
    for dy, dx in ((23, 41), (-29, 37), (31, -43), (-37, -31), (53, 7), (-59, 11), (13, 71), (-17, -79)):
        u, uw, ub = (np.roll(t, (dy, dx), (0, 1)) for t in (v, w, base)); t = open_ & (uw > 0)
        new[t] = (u * np.clip(norm(base) / np.maximum(norm(ub), 1), .4, 2.5)[..., None])[t]; open_ &= ~t
        edge = np.zeros_like(t); edge[:dy] = dy > 0; edge[dy:] |= dy < 0; edge[:, :dx] |= dx > 0; edge[:, dx:] |= dx < 0; round_ |= (t & edge).astype(np.uint8)          # what np.roll brought round from the far side of the box
    a = np.clip(g(q.astype(np.float32), 1.2) * 1.3, 0, 1)[..., None]
    bad = grains.judge(v, new, q > 0, w * (taken[y0:y1, x0:x1] == 0)) | (cv2.dilate(round_, k(2)) & q) | (cv2.dilate(SEEN[y0:y1, x0:x1], k(2)) & q); ROUND[y0:y1, x0:x1] |= round_; OLD.append((x0, y0, new.astype(np.float32), a, q, bad)); WRONG[y0:y1, x0:x1] |= bad | (cv2.dilate(whole, k(3)) & cv2.dilate(bad, k(6)) & (1 - q) & z)
def under(done, keep):
    """the old cover, everywhere but on a light thing that it bit: that comes back from the master. The new covers go on top"""
    back = WRONG & (1 - done) & ((Q == 0) | (keep > 0)).astype(np.uint8); back = cv2.morphologyEx(back, cv2.MORPH_OPEN, k(1))
    for x0, y0, new, a, q, bad in OLD:
        y1, x1 = y0 + q.shape[0], x0 + q.shape[1]; a = a * (1 - np.clip(g(back[y0:y1, x0:x1].astype(np.float32), .8) * 1.5, 0, 1))[..., None]; v = np.asarray(m[y0:y1, x0:x1]) * DN
        m[y0:y1, x0:x1] = (v * (1 - a) + new * a) / DN; fill[y0:y1, x0:x1] |= q & (1 - back[y0:y1, x0:x1])
done, places, reach = grains.cover(m, Q, Z, taken, DN, WRONG, under); fill |= done    # mend 1: only what the old cover got wrong is covered anew; elsewhere it stays, to the px
print('from round the edge of a box: %d px; of the old cover %d px, wrong %d px' % (ROUND.sum(), (cv2.dilate(Q, k(3)) > 0).sum(), WRONG.sum()))
json.dump(dict(places=places, reach=reach), open(D + 'grains.json', 'w')); cv2.imwrite(D + 'grains.png', WRONG * 255); cv2.imwrite(D + 'round.png', ROUND * 255)
m.flush(); np.save(D + 'cut.npy', (np.clip(g(cut.astype(np.float32), 1.5) * 1.6, 0, 1) * 255).astype(np.uint8))
mask = cv2.resize(np.load(D + 'mask4.npy'), (W, H), interpolation=cv2.INTER_NEAREST) > .5
print('filled: %.3f %% of the animal' % (100 * (fill > 0)[mask].sum() / mask.sum()))
cv2.imwrite(D + 'fill.png', fill * 255)
