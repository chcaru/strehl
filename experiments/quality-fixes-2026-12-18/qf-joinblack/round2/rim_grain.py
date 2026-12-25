"""Is the fine grain on the rim of the pit at 5100,5480 noise or texture? Green, detail finer than 1.5 px, in two boxes of the rim. Noise is new in every plane; texture is in the next plane too.
For each plane: its detail, and how it goes with the next plane's (1 = the same pattern, 0 = noise); then each fold against the planes next to the sharpest. Must read near 0: the same planes with the box moved by 7 px.
    python -B rim_grain.py"""
from scipy import ndimage as nd

from merge import *
from mine import guard
import win

guard(6)


def laid(v):
    o = np.empty((2 * v.shape[1], 2 * v.shape[2]), '<f4')
    for p, (dx, dy, c) in zip(v, win.SITES):
        if c == 1:
            o[dy::2, dx::2] = p
    return o


fine = lambda a: a - nd.gaussian_filter(a, 1.5)
like = lambda a, b: float(np.corrcoef(a.ravel(), b.ravel())[0, 1])
A = {k: laid(engine(e)) for k, e in (('today', 'today'), ('round 1', 'mend'), ('round 2', 'two'))}
for name, x, y in (('teal rim', 5070, 5480), ('yellow rim', 5136, 5450)):
    a, b = x - CORNER[0], 2 * win.w - 1 - (y - CORNER[1])
    s, far = np.s_[a - 12:a + 12, b - 20:b + 20], np.s_[a - 5:a + 19, b - 20:b + 20]
    big = np.s_[a - 40:a + 40, b - 40:b + 40]
    P = {}
    for q, p in win.planes('mend', colour=1):
        z = np.zeros(p.shape, '<f4'); z[big] = fine(p[big]); P[q] = z[s].copy(), z[far].copy()
    size = {q: v[0].std() for q, v in P.items()}
    top = max(size, key=size.get)
    print(name, 'sharpest plane', top, '| detail and likeness to the next plane:', ', '.join('%d %.0f %.2f' % (q, size[q], like(P[q][0], P[q + 1][0])) for q in range(top - 3, top + 4) if q + 1 in P), '| moved box %.2f' % like(P[top][0], P[top + 1][1]))
    Z = {}
    for k, v in A.items():
        z = np.zeros(v.shape, '<f4'); z[big] = fine(v[big])
        Z[k] = z[s]
        print('   %-8s detail %.0f, likeness to planes %d to %d:' % (k, z[s].std(), top - 2, top + 2), ' '.join('%.2f' % like(z[s], P[q][0]) for q in range(top - 2, top + 3) if q in P))
    print('   all planes: detail, likeness to the next, to today, round 1, round 2')
    for q in sorted(P):
        if q + 1 in P and size[q] > .3 * size[top]:
            print('     %d %4.0f  %.2f  %5.2f %5.2f %5.2f' % (q, size[q], like(P[q][0], P[q + 1][0]), *(like(P[q][0], Z[k]) for k in A)))
print('peak %.2f' % guard.peak)
