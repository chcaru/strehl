"""Fibres, crumbs and grains off the animal. m/NAME/clean.npy: the master with the holes filled; fill4.npy, fill.png: every filled place.

Each hole is filled with a piece of the picture's own neighbourhood (light in DN, before any tone), chosen by how well its rim fits,
its light eased to the rim. That is NOT what lay under the dust: these places are DRAWN and marked. Hairs of the animal (the two
tufts on the shoulders, the hairs in the pits, the bristles) and scratches stay.

Every place stands in hand.py."""
import cv2, numpy as np
from where import D
import sys
from hand import S, C, G, GP, F, S2, C2, S3, C3
N = sys.argv[1] if len(sys.argv) > 1 else ''                                    # '2': the finished C, with S2 and C2
if N: S = S + S2; C = [c for c in C if c[:2] not in [k[:2] for k in C2]] + C2
if N == '3': S = S + S3; C = C + C3                                                 # the crossed capture shows more dust
DN = 14848.

def g(x, s): return cv2.GaussianBlur(x, (0, 0), s)
def norm(v): return np.maximum(.5 * (v @ np.array([.2126, .7152, .0722], np.float32)) + .5 * v.max(-1), 0)


def heal(m, hole, all_, up_down=False):
    """hole: (x0, y0, mask) with 30 px of margin round it. The piece is chosen by the light AND the hue of its rim (the skin here changes hue across a
    band of 100 px), and eased to the rim in each of the three colours."""
    x0, y0, h = hole; H, W = h.shape
    ring = (cv2.dilate(h, np.ones((25, 25), np.uint8)) > 0) & (h == 0) & (all_[y0:y0 + H, x0:x0 + W] == 0)
    L = lambda a: np.log2(np.maximum(a, 0) + 4); hue = lambda q: np.stack([q[..., 0] - q[..., 1], q[..., 2] - q[..., 1]], -1)
    G = lambda a: np.stack([g(a[..., i], 2) for i in range(3)], -1)
    v = m[y0:y0 + H, x0:x0 + W]; l = L(G(v)); best = None
    fixed = up_down if type(up_down) is int else 0                               # a distance straight below, set by hand
    for r in ([fixed] if fixed else range(max(40, int(min(H, W) * .55)), 330, 14)):
        for a in ([np.pi / 2] if fixed else [np.pi / 2, -np.pi / 2] if up_down else np.linspace(0, 2 * np.pi, max(8, int(r / 7)), endpoint=False)):
            x, y = x0 + int(r * np.cos(a)), y0 + int(r * np.sin(a))
            if x < 0 or y < 0 or x + W > m.shape[1] or y + H > m.shape[0] or all_[y:y + H, x:x + W][h > 0].any(): continue
            q = L(G(m[y:y + H, x:x + W])); d = np.abs(q - l)[ring].mean() + 1.5 * np.abs(hue(q) - hue(l))[ring].mean()
            i = q[h > 0].mean(-1); c = d + abs(np.median(i) - np.median(l[ring].mean(-1))) + .15 * i.std()
            if best is None or c < best[0]: best = (c, x, y)
    c, x, y = best
    u = m[y:y + H, x:x + W].copy(); q = L(G(u))
    w = ring.astype(np.float32); e = np.stack([g(np.clip(l[..., i] - q[..., i], -1.5, 1.5) * w, 14) for i in range(3)], -1) / np.maximum(g(w, 14), 1e-3)[..., None]
    a = np.clip(g((cv2.dilate(h, np.ones((3, 3), np.uint8)) > 0).astype(np.float32), 1.5), 0, 1)[..., None]
    m[y0:y0 + H, x0:x0 + W] = v * (1 - a) + u * np.exp2(np.clip(e, -1, 1)) * a
    return x - x0, y - y0, round(float(c), 2)


M = np.load(D + 'up.npy', mmap_mode='r')
np.save(D + 'clean%s.npy' % N, M); m = np.load(D + 'clean%s.npy' % N, mmap_mode='r+')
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
for s in S: holes.append(shape('s', s) + (s[2] if len(s) > 2 else False,))
for c in C: holes.append(shape('c', c) + (False,))
for x, y, h, _ in holes: fill[y:y + h.shape[0], x:x + h.shape[1]] |= h
for x, y, h, v in holes:
    b = 340; X0, Y0 = max(x - b, 0), max(y - b, 0)
    t = np.asarray(m[Y0:y + h.shape[0] + b, X0:x + h.shape[1] + b]) * DN
    print((x, y), heal(t, (x - X0, y - Y0, h), fill[Y0:y + h.shape[0] + b, X0:x + h.shape[1] + b], v))
    m[Y0:y + h.shape[0] + b, X0:x + h.shape[1] + b] = t / DN
cut = np.zeros((H, W), np.uint8)
for q in GP: cv2.fillPoly(cut, [np.array(q, np.int32)], 1)
fill |= cut
for s in G:
    x, y, h = shape('s', s); cut[y:y + h.shape[0], x:x + h.shape[1]] |= h; fill[y:y + h.shape[0], x:x + h.shape[1]] |= h
k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
for p in F:
    p = np.array(p); x0, y0 = p.min(0); x1, y1 = p.max(0)
    v = np.asarray(m[y0:y1, x0:x1]) * DN; z = np.zeros(v.shape[:2], np.uint8); cv2.fillPoly(z, [p.astype(np.int32) - [x0, y0]], 1)
    r = [g(v[..., i], 1) for i in range(3)]; n = g(norm(v), 1)
    top = np.log2(n + 3) - np.log2(cv2.morphologyEx(n, cv2.MORPH_OPEN, k(9)) + 3)
    q = ((r[0] > 1.12 * r[1]) & (r[0] > 1.25 * r[2]) & (n > 25) & (top > .8)).astype(np.uint8) * z
    q = cv2.dilate(q, k(3)); w = 1 - q.astype(np.float32)
    l = np.log2(np.maximum(norm(v), 0) + 3)
    base = np.stack([g(np.minimum(v[..., i], 90) * w, 7) for i in range(3)], -1) / np.maximum(g(w, 7), 1e-3)[..., None]
    new = base.copy(); open_ = q > 0                                               # the first clean place near by lends its skin, at the light of this place
    for dy, dx in ((23, 41), (-29, 37), (31, -43), (-37, -31), (53, 7), (-59, 11), (13, 71), (-17, -79)):
        u, uw, ub = (np.roll(t, (dy, dx), (0, 1)) for t in (v, w, base)); t = open_ & (uw > 0)
        new[t] = (u * np.clip(norm(base) / np.maximum(norm(ub), 1), .4, 2.5)[..., None])[t]; open_ &= ~t
    a = np.clip(g(q.astype(np.float32), 1.2) * 1.3, 0, 1)[..., None]
    m[y0:y1, x0:x1] = (v * (1 - a) + new * a) / DN; fill[y0:y1, x0:x1] |= q
m.flush(); np.save(D + 'cut%s.npy' % N, (np.clip(g(cut.astype(np.float32), 1.5) * 1.6, 0, 1) * 255).astype(np.uint8))
mask = cv2.resize(np.load(D + 'mask4.npy'), (W, H), interpolation=cv2.INTER_NEAREST) > .5
print('filled: %.3f %% of the animal' % (100 * (fill > 0)[mask].sum() / mask.sum()))
cv2.imwrite(D + 'fill%s.png' % N, fill * 255)
