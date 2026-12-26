"""Crops for the limit: sharp plane, limit 2, limit 3, native 80 px at 4x, green in grey with one display a row, and camera colours below.   python -B limcrop.py"""
from lib import *
import lib
P = [('dragonfly', KEPT / 'dragonfly', 'dragonfly', 2837, 3011, 97), ('dragonfly', KEPT / 'dragonfly', 'dragonfly', 2837, 3011, 103), ('dragonfly', KEPT / 'dragonfly', 'dragonfly', 2833, 3097, 81), ('ground', KEPT / '300be2a2eb35247acef07706', 'scarab', 2153, 3779, 129), ('ground', KEPT / '300be2a2eb35247acef07706', 'scarab', 2431, 3271, 132), ('beetle', KEPT / 'beetle', 'beetle', 3539, 3014, 99)]
rows = []
for n, folder, sub, x, y, k in P:
    lib.KEPT, key = folder.parent, folder.name; x0, y0, *_ = frame(key); M = matrix(sub); q = lambda o: np.s_[y - y0 - o - 40:y - y0 - o + 40, x - x0 - o - 40:x - x0 - o + 40]; idx = numbers(key).index(k)
    a = [plane(key, idx)[q(0)] @ M] + [np.asarray(np.load(OUT / n / ('limit-%s.npy' % l), mmap_mode='r')[q(OFF)]) for l in '23']; top = np.percentile(a[0], 99.7)
    im = np.hstack([np.pad((255 * np.clip(np.maximum(v, 0) / top, 0, 1) ** (1 / 2.2)).astype('u1').repeat(4, 0).repeat(4, 1), ((16, 4), (0, 6), (0, 0))) for v in a]).copy(); cv2.putText(im, '%s %d,%d  shot %d | limit 2 | limit 3' % (n, x, y, k), (4, 12), 0, .42, (255, 255, 0), 1, 16); rows.append(im)
cv2.imwrite(str(OUT / 'limit-1.png'), np.vstack(rows[:3])[..., ::-1]); cv2.imwrite(str(OUT / 'limit-2.png'), np.vstack(rows[3:])[..., ::-1]); print('drawn')
