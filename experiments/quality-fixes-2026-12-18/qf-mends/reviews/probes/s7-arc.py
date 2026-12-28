"""Two lines that went in the carried parts, an arc and a yellow streak, through every sixth plane of the window: a hair before or behind would come into focus somewhere, the rim of a blurred glint only swells."""
from base import *
w = win('three'); x0, y0 = w.where(0, 0); P = {(3447, 2216): [], (3834, 2661): [], (3415, 2519): []}; h = 13
for k in range(0, len(w.numbers), 6):
    p = w.planes[k]
    for (x, y), l in P.items(): c = np.sqrt(np.maximum(np.array(p[y - y0 - h:y - y0 + h + 1, x - x0 - h:x - x0 + h + 1], np.float32), 0)); q = np.uint8(np.clip(c / np.quantile(c, .97) * 200, 0, 255)).repeat(4, 0).repeat(4, 1); q = np.pad(q, ((14, 1), (1, 1), (0, 0))); cv2.putText(q, str(k), (3, 11), 0, .4, (255,) * 3, 1); l.append(q)
for (x, y), l in P.items(): v = [np.pad(np.uint8(np.asarray(pic(n)[y - Y - h:y - Y + h + 1, x - h:x + h + 1]) // 257).repeat(4, 0).repeat(4, 1), ((14, 1), (1, 1), (0, 0))) for n in ('newer', 'candidate')]; l[:0] = v; l += [l[0] * 0] * (-len(l) % 12)
cv2.imwrite(str(O / 's7.png'), np.vstack([np.hstack(l[i:i + 12]) for l in P.values() for i in range(0, len(l), 12)])[..., ::-1])
