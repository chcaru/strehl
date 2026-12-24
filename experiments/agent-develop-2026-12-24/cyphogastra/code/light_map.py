"""python light_map.py out.png : the light map of the finished C over the animal's outline, in stops of the level shown. Blue: taken down, orange: lifted, grey: not moved."""
import sys, cv2, numpy as np
from where import D, W
from hand_over import framed
from grade import wide
import finished
F = wide(finished.p); finished.p['fields'](F); d = F['matched']; m = F['m'] > .5; b = np.load(D + 'body4.npy') > 0
print('body moved: 1, 25, 50, 75, 99 %', np.percentile(d[b], [1, 25, 50, 75, 99]).round(2), 'least, most', d[b].min().round(2), d[b].max().round(2), '; within a quarter stop %.0f %%' % (100 * (abs(d[b]) < .25).mean()))
def colour(v):
    t = np.clip(v / 1.5, -1, 1)[..., None]; mid, lo, hi = np.float32([200, 200, 200]), np.float32([25, 80, 170]), np.float32([215, 95, 10])
    return np.where(t < 0, mid + (lo - mid) * -t, mid + (hi - mid) * t)
o = np.where(m[..., None], colour(d), 16.).astype(np.uint8); x0, y0, x1, y1 = 25, 151, 1584, 2254; o = o[y0:y1, x0:x1].copy()
f = cv2.GaussianBlur(d, (0, 0), 8)[y0:y1, x0:x1]
for s in (-1., -.5, .5, 1.):
    c = [k for k in cv2.findContours(((f * np.sign(s) >= abs(s)) & m[y0:y1, x0:x1]).astype(np.uint8), 0, 2)[0] if cv2.contourArea(k) > 5000]; cv2.drawContours(o, c, -1, (40, 40, 40), 2)
    if c:
        k = max(c, key=cv2.contourArea); x, y = (k[k[..., 1].argmin()] if abs(s) == .5 else k[k[..., 1].argmax()])[0]; t_ = '%+g' % s; q = cv2.getTextSize(t_, 0, .9, 2)[0][0]
        cv2.putText(o, t_, (int(x - q / 2), int(y + (-12 if abs(s) == .5 else 34))), 0, .9, (20, 20, 20), 2, cv2.LINE_AA)
p = np.full((230, o.shape[1], 3), 16, np.uint8); w = 900; g0 = (o.shape[1] - w) // 2; p[90:130, g0:g0 + w] = colour(np.tile(np.linspace(-1.5, 1.5, w), (40, 1)))
def text(s, x, y, k=.95): q = cv2.getTextSize(s, 0, k, 2)[0][0]; cv2.putText(p, s, (int(x - q / 2), y), 0, k, (235, 235, 235), 2, cv2.LINE_AA)
text('C finished: the light map, computed (no lamp). Stops', o.shape[1] / 2, 55)
for s in (-1.5, -1, -.5, 0, .5, 1, 1.5): x = g0 + (s + 1.5) / 3 * w; p[130:140, int(min(x, g0 + w - 2)):int(x) + 2] = 235; text('%+g' % s if s else '0', x, 172, .85)
text('taken down', g0 - 130, 120, .8); text('lifted', g0 + w + 90, 120, .8)
cv2.imwrite(sys.argv[1], np.vstack([p, o])[..., ::-1])
