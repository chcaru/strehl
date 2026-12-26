"""Do the other lane's folds lie where they should? Finds, for each window, the turn and the offset at which its `today` is the kept merge to the DN, by a search and not by assumption.
Fails on: the same array one px off, and the haze arm in today's place (both are printed)."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat
import numpy as np
import cv2
LOST = mat.G / 'qf-lostdrawing/out'

if __name__ == '__main__':
    mat.guard(2.4)
    for s in mat.SUBJECTS:
        W = np.array(mat._window(s).whole, 'f4'); a = np.load(LOST / s / 'today.npy', mmap_mode='r'); print(s, 'kept merge', W.shape, 'corner', mat.corner(s), '| today', a.shape, a.dtype)
        best = None
        for t in range(4):
            q = np.rot90(a, t); h, w = q.shape[:2]
            if h > W.shape[0] or w > W.shape[1]: continue
            i, j = h // 2 - 100, w // 2 - 100; p = np.ascontiguousarray(q[i:i + 200, j:j + 200, 1]).astype('f4')
            r = cv2.matchTemplate(W[..., 1], p, cv2.TM_CCOEFF_NORMED); y, x = np.unravel_index(r.argmax(), r.shape)
            if best is None or r.max() > best[0]: best = (r.max(), t, y - i, x - j)
        c, t, y, x = best; q = np.rot90(a, t); h, w = q.shape[:2]; d = lambda A, y, x: np.abs(np.asarray(A, 'f4') - W[y:y + h, x:x + w])
        e = d(q, y, x); b = d(np.rot90(np.load(LOST / s / 'haze.npy', mmap_mode='r'), t), y, x)
        print('   turn %d, offset x %d y %d, alike %.5f | difference: middle %.3f, 99 %% under %.3f, greatest %.1f DN | one px off: middle %.2f | haze: middle %.3f, 99 %% %.1f' % (t, x, y, c, np.median(e), np.percentile(e, 99), e.max(), np.median(d(q, y, x + 1)), np.median(b), np.percentile(b, 99)))
        X, Y = mat.corner(s); print('   so it covers x %d to %d, y %d to %d' % (X + x, X + x + w, Y + y, Y + y + h))
