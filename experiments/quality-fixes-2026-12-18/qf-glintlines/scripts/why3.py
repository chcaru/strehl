"""Is what a poor witness shows wider than a hair? Narrow top-hat (3x3 sites) over the guard's own, in the merge, at the sites the guard lets stay."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
import cv2
from why2 import *
def hat3(v, r): k = cv2.getStructuringElement(cv2.MORPH_RECT, (2*r+1, 2*r+1)); v = v.astype(F); return v-cv2.morphologyEx(v, cv2.MORPH_OPEN, k)
H1 = {n: {r: hat3(S[n].m[1], r) for r in (1, 2, 3, 4)} for n in S}
def stat(n, x, y, f):
    s = S[n]; T = C[n]; i, j = map(int, s.l.w.site(x, y)); W_ = np.s_[j-6:j+7, i-6:i+7]; w = (f*np.maximum(T['m']-T['l'], 0))[W_]; w = w/max(w.sum(), 1e-9); a = {r: float((H1[n][r][W_]*w).sum()) for r in H1[n]}
    return 'r1/r2 %.2f r1/r4 %.2f r2/r4 %.2f | own r1/hat %.2f' % (a[1]/a[2], a[1]/a[4], a[2]/a[4], a[1]/max(float((T['hm'][W_]*w).sum()), 1e-9))
if __name__ == '__main__':
    for lab, n, x, y, sh in rows: print(lab, n, x, y, stat(n, x, y, C[n]['g'] if (x, y) != (2398, 4743) else np.ones_like(C[n]['g'])))
    for g_ in good: e = K[str(g_)]; print('better', g_, e['window'], stat(e['window'], e['x'], e['y'], C[e['window']]['g']))
