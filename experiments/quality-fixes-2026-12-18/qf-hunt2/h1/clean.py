"""The clean control at floor.py's lower limits: a single sharp shot in the merge's place, held against the other shots.   python -B clean.py <subject>"""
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
    g = cv2.blur(light(DEC[shown]), (9, 9)) / np.maximum(cv2.blur(light(np.array(mat.finished(s))), (9, 9)), 1e-5)
    comp = np.load(OUT / f'{s}-comp.npy')
    v = Held('low-clean', comp, mat.show(comp * g[..., None]), but=best)
    del shown, g, comp
    M = np.array(mat.MATRIX[s], 'f4').T
    for k in range(mat.count(s)):
        P = (mat.plane(s, k) / mat.WHITE) @ M
        v.meet(k, P, cv2.blur(P, (3, 3)), cv2.blur(P, (5, 5)))
    v.save(s)
    ok = (v.F >= 5) & (v.F < 900)
    on, sc = np.zeros((H, W), np.uint8), np.zeros((H, W), 'f4')
    on[v.i[ok], v.j[ok]], sc[v.i[ok], v.j[ok]] = 1, np.minimum(v.D, v.F)[ok]
    print(s, 'clean control, D 5, L .15, F 5: odd px %d, false %d, places %d' % (len(v.i), ok.sum(), len(places(on, sc))), flush=True)
