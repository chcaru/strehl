"""False colour by the floor: does one colour of a point come through while the others lie on the least value that any plane has there?
    python -B floor.py <subject>
Dimmer px than false.py: D >= 5, L >= .15, on the picture as developed (dragonfly) or as chosen (beetle, scarab). F and Fall as there.
For each such px, in camera colours before the finish (the whole render's merge as the window keeps it): the merge over the least value of
all planes, for red, green and blue, in the px. 1.00 = the merge lies on the floor (the clamp put it there or it is truly the least)."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
import false
from false import *

if __name__ == '__main__':
    mat.guard(2.)
    s = sys.argv[1]
    false.TD, false.TL = 5., .15
    false.NEAR, best = nearest(s)
    X, Y = mat.corner(s)
    H, W = mat.shape(s)
    if s == 'dragonfly':
        shown = np.array(mat.seen(s))
    else:
        dx, dy = mat.frame(s)
        shown = (mat.final(s, X - dx, Y - dy, W, H) >> 8).astype(np.uint8)
    V = [Held('low', np.array(mat.finished(s)), shown), Held('low-rule', np.array(mat.finished(s, 'rule-no-layer')), np.array(mat.seen(s, 'rule-no-layer')))] if s == 'dragonfly' else [Held('low', np.array(mat.finished(s)), shown)]
    del shown
    print({v.name: len(v.i) for v in V}, flush=True)
    M = np.array(mat.MATRIX[s], 'f4').T
    least = np.full((H, W, 3), 1e9, 'f4')
    t0 = time.time()
    for k in range(mat.count(s)):
        P = mat.plane(s, k)
        np.minimum(least, P, out=least)
        P = (P / mat.WHITE) @ M
        B3, B5 = cv2.blur(P, (3, 3)), cv2.blur(P, (5, 5))
        for v in V:
            v.meet(k, P, B3, B5)
        if k % 40 == 0:
            print(k, time.time() - t0, flush=True)
    for v in V:
        v.save(s)
    np.save(OUT / f'{s}-least.npy', least.astype('f4'))
