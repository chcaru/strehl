"""The animal, at a quarter of the size: by what it holds (fine structure, red light), closed, joined with the shapes of hand.py. The two sides
of the body are smooth curves through the found rim: the shell has no steps, the dust on it has. Writes quarter.npy, mask4.npy and body.npy.

The ground is grey-blue haze of 4 to 5 DN without structure; the dark shell near the rim is DARKER than that haze, so light
alone cannot find the rim. Structure can: the shell is dusty to its very edge."""
import cv2, numpy as np
from scipy.signal import savgol_filter, medfilt
from place import D as W
from hand import ADD, CUT, GAP_L, GAP_R, AT_L, AT_R, JOIN
DN = 14848.
cv2.setNumThreads(4)


def disc(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)


def drop(b, n):
    k, lab, st, _ = cv2.connectedComponentsWithStats(b.astype(np.uint8), connectivity=8)
    return np.isin(lab, 1 + np.flatnonzero(st[1:, 4] > n))


m = np.load(W + 'up.npy', mmap_mode='r')
H, Wd = m.shape[:2]
q = np.empty((H // 4, Wd // 4, 3), np.float32); st = np.empty((H // 4, Wd // 4), np.float32)
for y in range(0, H, 1056):
    a, b = max(y - 32, 0), min(y + 1056 + 32, H)
    c = np.clip(np.asarray(m[a:b]) * DN, -50, 4000)
    n = c.max(-1)
    d = np.abs(cv2.GaussianBlur(n, (0, 0), 1.5) - cv2.GaussianBlur(n, (0, 0), 5))
    i = slice((y - a) , (y - a) + 1056)
    q[y // 4:(y + 1056) // 4] = c[i].reshape(264, 4, Wd // 4, 4, 3).mean((1, 3))
    st[y // 4:(y + 1056) // 4] = d[i].reshape(264, 4, Wd // 4, 4).max((1, 3))
np.save(W + 'quarter.npy', q)
r = cv2.GaussianBlur(q[..., 0], (0, 0), 1)
core = (st > 9) | (r > 14)
core = drop(core, 12)
body = cv2.morphologyEx(core.astype(np.uint8), cv2.MORPH_CLOSE, disc(14)) > 0
k, lab, s, _ = cv2.connectedComponentsWithStats(1 - body.astype(np.uint8), connectivity=4)
body |= np.isin(lab, 1 + np.flatnonzero(s[1:, 4] < 6000))
body = cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_OPEN, disc(5)) > 0
body = drop(body, 4000)
b = body.astype(np.uint8); H, Wd = b.shape
for p in ADD: cv2.fillPoly(b, [np.array(p, np.int32)], 1)
b0 = b.copy()
rows = np.arange(560, H)
def side(gaps, right, at):
    x = np.array([np.flatnonzero(b[y])[-1 if right else 0] if b[y].any() else 0 for y in rows], float)
    ok = np.ones(len(rows), bool)
    for a, c in gaps: ok[(rows >= a) & (rows <= c)] = False
    for r_, c_ in at: x[r_ - 560] = c_; ok[r_ - 560] = True
    x = np.interp(rows, rows[ok], x[ok])
    x = medfilt(x, 31)
    return savgol_filter(x, 121, 2)
xl, xr = side(GAP_L, False, AT_L), side(GAP_R, True, AT_R)
X = np.arange(Wd)[None]
body = np.zeros_like(b); body[560:] = (X >= xl[:, None]) & (X <= xr[:, None])
r = cv2.GaussianBlur(q[..., 0], (0, 0), 1)
red = ((r > 14) & (r > 1.1 * cv2.GaussianBlur(q[..., 2], (0, 0), 1))).astype(np.uint8)
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
limb = cv2.morphologyEx(cv2.morphologyEx(red, cv2.MORPH_CLOSE, k), cv2.MORPH_OPEN, k)
n, lab, st, _ = cv2.connectedComponentsWithStats(limb); limb = np.isin(lab, 1 + np.flatnonzero(st[1:, 4] > 1500)).astype(np.uint8)
limb = cv2.morphologyEx(limb, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))   # a violet glint on an orange leg is still leg
for p in CUT: cv2.fillPoly(b0, [np.array(p, np.int32)], 0)
out = body | (limb & b0); out[:560] |= b0[:560]
x0, y0, x1, y1 = JOIN; out[y0:y1, x0:x1] = cv2.morphologyEx(out[y0:y1, x0:x1], cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
n, lab, st, _ = cv2.connectedComponentsWithStats(1 - out, connectivity=4)                                 # no holes inside the animal
for i in range(1, n):
    if st[i, 4] < 1500: out[lab == i] = 1
f = cv2.GaussianBlur(out.astype(np.float32), (0, 0), 1.5) > .5
np.save(W + 'mask4.npy', f.astype(np.float32))
np.save(W + 'body.npy', (cv2.resize(f.astype(np.uint8), (4 * Wd, 4 * H), interpolation=cv2.INTER_NEAREST) > 0).astype(np.uint8))
