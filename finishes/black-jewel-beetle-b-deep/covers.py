"""The loose red and tan grains of four fields, found by colour and covered with the skin beside them. The covers are DRAWN and marked.

Each is judged (colour, light, bites out of light things); what fails is laid anew by grains.py. On another merge than the chosen one a
grain is covered only where the chosen picture has a cover."""
import cv2, numpy as np
import grains
from place import D, kept
from hand import F
from marks import fills, cuts
DN = 14848.


def g(x, s): return cv2.GaussianBlur(x, (0, 0), s)
def norm(v): return np.maximum(.5 * (v @ np.array([.2126, .7152, .0722], np.float32)) + .5 * v.max(-1), 0)


M = np.load(D + 'fills-1.npy', mmap_mode='r'); np.save(D + 'covered.npy', M); m = np.load(D + 'covered.npy', mmap_mode='r+')
H, W = m.shape[:2]; fill = cuts()[1]
for _, _, (x, y, h) in fills(1): fill[y:y + h.shape[0], x:x + h.shape[1]] |= h
k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
SEEN = (cv2.imread(D + 'unlike.png', 0) > 0).astype(np.uint8)                                      # covers of a first run that did not look like the skin round them, as its finished picture showed
Q = np.zeros((H, W), np.uint8); laid = Q.copy(); Z = Q.copy(); WRONG = Q.copy(); taken = fill.copy(); OLD = []; ROUND = Q.copy()
OLD_ONES = kept('filled.png'); ALLOW = cv2.dilate((cv2.imread(OLD_ONES, 0) > 0).astype(np.uint8), k(2)) if OLD_ONES else np.ones((H, W), np.uint8)      # on another merge a grain is covered only where the chosen picture covers one: a new find was seen by nobody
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
        m[y0:y1, x0:x1] = (v * (1 - a) + new * a) / DN; laid[y0:y1, x0:x1] |= (a[..., 0] > 0).astype(np.uint8); fill[y0:y1, x0:x1] |= q & (1 - back[y0:y1, x0:x1])
done, places, reach = grains.cover(m, Q, Z, taken, DN, WRONG, under, laid); fill |= done    # mend 1: only what the old cover got wrong is covered anew; elsewhere it stays, to the px
m.flush(); np.save(D + 'laid-covers.npy', laid); cv2.imwrite(D + 'filled.png', fill * 255)
print('%d covers laid anew' % len(places))
