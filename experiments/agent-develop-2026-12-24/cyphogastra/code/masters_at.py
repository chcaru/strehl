"""python masters_at.py out.png SIZE ZOOM x,y+... : framed places in both masters, each lifted by one gain a place (same for both within a place's own median), the outline drawn"""
import sys, cv2, numpy as np
from where import W
from see import enc
out, n, z = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); A = np.load(W + 'm/floor/up.npy', mmap_mode='r'); B = np.load(W + 'm/crossed/up.npy', mmap_mode='r'); al = np.load(W + '%s' % (sys.argv[5] if len(sys.argv) > 5 else 'm/floor/alpha.npy'), mmap_mode='r'); fl = np.zeros(al.shape, np.uint8); f = cv2.imread(W + 'm/floor/fill2.png', 0); R = []
for p in sys.argv[4].split('+'):
    x, y = map(int, p.split(',')); x += 100; y += 604; s = np.s_[max(y - n // 2, 0):y + n // 2, max(x - n // 2, 0):x + n // 2]; r = []
    c = [cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0] for m in ((np.asarray(al[s]) > 127).astype(np.uint8).repeat(z, 0).repeat(z, 1), (f[s] > 0).astype(np.uint8).repeat(z, 0).repeat(z, 1))]
    for m in (A, B):
        v = np.asarray(m[s]).clip(0, None); g = .18 / max(np.median(v.max(-1)), 6 / 14848); v = v * g; v = v / (1 + v.max(-1, keepdims=True) * .4); v = (enc(np.clip(v, 0, 1))[..., ::-1] * 255).astype(np.uint8).repeat(z, 0).repeat(z, 1); v = np.ascontiguousarray(v); cv2.putText(v, '%d,%d x%.0f' % (x - 100, y - 604, g), (4, 14), 0, .45, (255, 255, 255), 1); cv2.drawContours(v, c[0], -1, (0, 255, 255), 1); cv2.drawContours(v, c[1], -1, (255, 0, 255), 1); r.append(v)
    R.append(np.hstack(r))
cv2.imwrite(out, np.vstack(R))
