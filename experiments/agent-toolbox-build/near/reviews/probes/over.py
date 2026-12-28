"""An overview of a window for choosing hairs by eye: the merge in green, a ruled net every 100 px of the picture. python -B over.py <store name> <x> <y> <size>"""
from base import *
w = wide(sys.argv[1], 500); x0, y0 = w.where(0, 0); print(w.shape, (x0, y0))
if len(sys.argv) > 2:
    x, y, s = map(int, sys.argv[2:5]); v = np.asarray(w.whole)[y - y0:y - y0 + s, x - x0:x - x0 + s]; t = max(1, 1400 // s)
    p = show(v, np.quantile(v[..., 1], .985)).repeat(t, 0).repeat(t, 1).copy()
    for q in range(0, s, 50):
        cv2.putText(p, str(x + q), (q * t, 12), FACE, .4, (255, 255, 0), 1); cv2.putText(p, str(y + q), (0, q * t + 12), FACE, .4, (0, 255, 255), 1); p[q * t, ::6] = 128; p[::6, q * t] = 128
else:
    v = np.asarray(w.whole); f = max(1, int(np.ceil(max(v.shape) / 1500))); v = cv2.resize(v, None, fx=1 / f, fy=1 / f, interpolation=cv2.INTER_AREA); p = show(v, np.quantile(v[..., 1], .97)).copy()
    for q in range(0, max(p.shape), 200): cv2.putText(p, str(x0 + q * f), (q, 12), FACE, .4, (255, 255, 0), 1); cv2.putText(p, str(y0 + q * f), (0, q + 12), FACE, .4, (0, 255, 255), 1)
cv2.imwrite(str(OUT / 'over.png'), p[..., ::-1])
