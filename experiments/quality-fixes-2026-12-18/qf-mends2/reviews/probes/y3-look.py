"""What an eye sees: the places the author names, and the whole change, at true size, half size and as on a phone. shot | chosen | trial."""
from base import *
C, T, S = (np.asarray(part(n), np.float32) / k for n, k in (('chosen', 257), ('trial', 257), ('shot', 1)))
def cut(v, x, y, h, w): i, j = y - Y0, x - X0; return v[i - h:i + h, j - w:j + w]
sheet('named', [tile([cut(v, x, y, h, h) for v in (S, C, T)], f'{n} {x},{y}: shot | chosen | trial, {z} times', z) for n, x, y, h, z in (('smear', 4250, 3870, 60, 5), ('violet light', 4061, 3853, 20, 15), ('flat spot', 4210, 3858, 20, 15), ('flat spot', 4275, 3862, 20, 15), ('blue knob', 4918, 4346, 20, 15))], 1)
cv2.imwrite(str(O / 'true.png'), np.hstack([np.clip(cut(v, 4250, 3700, 480, 480), 0, 255).astype(np.uint8) for v in (C, T)])[..., ::-1])
sm = lambda v, k: cv2.resize(v, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA)
for n, k in (('half', 2), ('phone', 6336 / 1290)): a, b = sm(C, k), sm(T, k); d = np.abs(a - b).max(-1); print(n, 'px changed by over 5, 10, 20 steps', [int((d > e).sum()) for e in (5, 10, 20)], 'of', int((a.max(-1) > 0).sum()), 'most', round(float(d.max()), 1)); cv2.imwrite(str(O / f'{n}.png'), np.hstack([np.clip(v, 0, 255).astype(np.uint8) for v in (a, b)])[..., ::-1])
d = np.abs(C - T).max(-1); print('true size', [int((d > e).sum()) for e in (5, 10, 20, 40)], 'of', int((C.max(-1) > 0).sum()))
