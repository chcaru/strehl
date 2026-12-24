"""python specks.py [gentle] : the crumbs and fibres that crossed light shows, by one rule (too many to mark by hand). In: clean3.npy, out: specks.npy, and specks.png (what was changed).
Each colour's logarithm is compared with its own median over 21 px. Light, thin things standing about a stop or more above it go to the median; on the wing cases and the shield only.
A mirror's facets are kept: the rule fades out where the surroundings themselves are bright or the thing is more coloured than what lies round it."""
import cv2, sys, numpy as np
from where import D
from hand import TRUNK
cv2.setNumThreads(4); DN = 14848.; GENTLE = 'gentle' in sys.argv; N = 'specks2' if GENTLE else 'specks'      # gentle: only grey crumbs far above the skin; coloured points (the glints of the pits) and faint grain stay
st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1).astype(np.float32))
up = np.load(D + 'clean3.npy'); H, W = up.shape[:2]; b4 = np.zeros((H // 4, W // 4), np.uint8); cv2.fillPoly(b4, [np.array(TRUNK, np.int32) // 4], 1); Z = cv2.GaussianBlur(cv2.resize(b4.astype(np.float32), (W, H)), (0, 0), 6)
o = np.empty_like(up); G = np.zeros((H, W), np.uint8); L = np.array([.2126, .7152, .0722], np.float32)
for y in range(0, H, 1000):
    a, b = max(y - 40, 0), min(y + 1040, H); s = np.maximum(up[a:b], 0) * DN; v = np.log2(s + 3)
    m = np.stack([cv2.GaussianBlur(cv2.medianBlur((np.clip(v[..., k] / 14, 0, 1) * 255 + .5).astype(np.uint8), 21).astype(np.float32) * 14 / 255, (0, 0), 2) for k in range(3)], -1)
    base = np.maximum(2 ** m - 3, 0); lv = np.log2(s @ L + 3); lb = np.log2(base @ L + 3); t = lv - lb
    ch = lambda q: 1 - q.min(-1) / (q.max(-1) + 3)
    w = (st(t, 1.3, 2.3) * (1 - st(ch(s), .5, .72)) if GENTLE else st(t, .8, 1.6)) * (1 - st(lb, 6.2, 7.4)) * (1 - st(ch(s) - ch(base), .05, .3)) * Z[a:b]; w = cv2.GaussianBlur(cv2.dilate(w, np.ones((5, 5), np.uint8)), (0, 0), 1.2) * .85
    q = s * (1 - w[..., None]) + base * w[..., None]; o[y:y + 1000] = q[y - a:y - a + 1000] / DN; G[y:y + 1000] = (w * 255)[y - a:y - a + 1000]
np.save(D + N + '.npy', o); cv2.imwrite(D + N + '.png', G); print('changed by more than half: %.2f %% of wing cases and shield' % (100 * (G[Z > .5] > 127).mean()))
