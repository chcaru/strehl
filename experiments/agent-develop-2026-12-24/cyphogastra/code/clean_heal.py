"""eased(m, (x, y, rx, ry), down): an oval of the master taken from `down` px below it (above when negative), moved by the seam's lean, its light eased to the rim in each colour. In place."""
import cv2, numpy as np
from hand import AXIS
DN = 14848.; g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
def eased(m, c, down):
    x, y, rx, ry = c; p = 34; (xa, ya), (xb, yb) = AXIS; dx = int(round(down * (xb - xa) / (yb - ya))); s = np.s_[y - ry - p:y + ry + p, x - rx - p:x + rx + p]
    v = m[s].astype(np.float32) * DN; u = m[s[0].start + down:s[0].stop + down, s[1].start + dx:s[1].stop + dx].astype(np.float32) * DN; h = np.zeros(v.shape[:2], np.uint8); cv2.ellipse(h, (rx + p, ry + p), (rx, ry), 0, 0, 360, 1, -1)
    L = lambda a: np.log2(np.maximum(np.stack([g(a[..., i], 6) for i in range(3)], -1), 0) + 4); w = ((cv2.dilate(h, np.ones((25, 25), np.uint8)) > 0) & (h == 0)).astype(np.float32)
    e = np.clip(L(v) - L(u), -1, 1) * w[..., None]; e = np.stack([g(e[..., i], 14) for i in range(3)], -1) / np.maximum(g(w, 14), 1e-3)[..., None]; a = np.clip(g(h.astype(np.float32), 1.5), 0, 1)[..., None]
    m[s] = (v * (1 - a) + u * np.exp2(e) * a) / DN
    print('cover at', c, 'from', dx, down)
