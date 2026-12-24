"""mask4.npy: what mask.py found, joined with the hand shapes of hand.py. The two sides of the body are smooth curves
through the found rim: the shell has no steps, the dust on it has."""
import cv2, numpy as np
from scipy.signal import savgol_filter, medfilt
from where import D as W
from hand import ADD, CUT, GAP_L, GAP_R, AT_L, AT_R, JOIN
b = np.load(W + 'auto4.npy').astype(np.uint8); H, Wd = b.shape
for p in ADD: cv2.fillPoly(b, [np.array(p, np.int32)], 1)
b0 = b.copy()
q = np.load(W + 'quarter.npy')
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
from see import enc
v = np.maximum(q, 0) / 14848 * 2 ** 8; m = v.max(-1, keepdims=True); v = enc(v * (1 - np.exp(-m)) / np.maximum(m, 1e-9))
o = (v[..., ::-1] * 255).astype(np.uint8).copy(); cs, _ = cv2.findContours(f.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
cv2.drawContours(o, cs, -1, (0, 0, 255), 1); cv2.imwrite(W + 'mask-proof.png', o)
print('share of the frame', f.mean())
