"""The animal: by what it holds (fine structure, red light), closed, plus HAND shapes. Writes mask4.npy (quarter size) and a proof.

The ground is grey-blue haze of 4 to 5 DN without structure; the dark shell near the rim is DARKER than that haze, so light
alone cannot find the rim. Structure can: the shell is dusty to its very edge."""
import cv2, numpy as np
from see import enc
from where import D as W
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
np.save(W + 'auto4.npy', body)
v = np.maximum(q, 0) / DN * 2 ** 8
n = v.max(-1, keepdims=True); t = 1 - np.exp(-n); v = enc(v * t / np.maximum(n, 1e-9))
o = (v[..., ::-1] * 255).astype(np.uint8).copy()
cs, _ = cv2.findContours(body.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
cv2.drawContours(o, cs, -1, (0, 0, 255), 2)
for i in range(0, 1584, 100): cv2.putText(o, str(i), (i, 12), 0, .4, (255, 255, 255), 1)
for i in range(0, 2376, 100): cv2.putText(o, str(i), (0, i + 12), 0, .4, (255, 255, 255), 1)
cv2.imwrite(W + 'mask-proof.jpg', o)
