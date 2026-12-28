"""The eight discs at 7 times, 39 px wide: newer | before | now | now with the px 1 px round the disc's edge marked | the fine step alone (less a 1.2 px blur, x4 on grey) newer and now | newer less now, x3 on grey."""
from base3 import *
V = [arr(n) for n in (NEWER, BEFORE, BOTH)]; t = []; h = 19
for x, y, r in ((2565, 2978, 6), (3919, 5506, 4), (4068, 5270, 3), (2606, 2824, 6), (2496, 4511, 8), (2368, 4507, 6), (3348, 5711, 8), (3110, 5583, 7)):
    a, b, c = (crop(v, x, y, h) for v in V); fine = lambda v: np.clip(128 + 4 * (v - cv2.GaussianBlur(v, (0, 0), 1.2)).mean(-1, keepdims=True).repeat(3, -1), 0, 255); i, j = np.mgrid[-h:h + 1, -h:h + 1]; m = c.copy(); m[np.abs(np.hypot(i, j) - r - 4) < .5] = 255; t.append(tile([a, b, c, m, fine(a), fine(c), np.clip(128 + 3 * (c - a), 0, 255)], f'{x},{y} r{r} newer | before | NOW | edge | fine step newer, now | now less newer x3', 7))
for i in (0, 4): sheet(f'v2-{i // 4}', t[i:i + 4])
