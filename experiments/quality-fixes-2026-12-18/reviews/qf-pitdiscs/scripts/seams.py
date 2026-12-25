"""The seam at the gate's edge, by medians, without glints.   WIN=.. python seams.py <cure> [planted]"""
import sys, numpy as np, cv2, replay as r, blocks as b
from scipy import ndimage as nd
LOOSE = 'loose' in sys.argv; name = sys.argv[1] if len(sys.argv) > 1 else 'v-c2'; g = lambda n: np.load(r.G / f'out/{n}.npy')[..., 1].astype(np.float32); today, cure, all_ = g('my-rule'), g(name), g('v-c3'); m = np.load(r.G / f'out/{name}-mask.npy') > .5; w = r.window(); x0, y0 = w.where(0, 0); planted = cure * np.where(m, 1.08, 1)
def arcs(contour, box, pics, ref, drop=True):
    """[arc, picture]: median of the 3 px inside less the median of the 3 px outside, less the reference's, over the arc's light"""
    s = np.s_[box[1]:box[3], box[0]:box[2]]; q = contour[s]; inn, out = nd.distance_transform_edt(q), nd.distance_transform_edt(~q); A, B = (inn > 0) & (inn <= 3), (out > 0) & (out <= 3); ii, jj = np.indices(q.shape); key = np.where(A | B, (ii // 16) * 10000 + jj // 16, -1); P = [p[s] for p in pics]; R = ref[s]; got = []; cut = 0
    hot = np.maximum(cv2.dilate(R, np.ones((13, 13))), cv2.dilate(np.maximum.reduce(P), np.ones((13, 13)))); order = np.argsort(key.ravel()); k = key.ravel()[order]; ed = np.flatnonzero(np.diff(k)) + 1
    for o in np.split(order, ed):
        if key.ravel()[o[0]] < 0: continue
        a, e = o[A.ravel()[o]], o[B.ravel()[o]]
        if len(a) < 12 or len(e) < 12: continue
        light = np.median(R.ravel()[o])
        if light < 5: continue
        if (hot.ravel()[o].max() > 2000) if LOOSE else (hot.ravel()[o].max() > 3 * np.median(P[0].ravel()[o]) and hot.ravel()[o].max() > 3 * light): cut += 1; continue
        step = lambda p: np.median(p.ravel()[a]) - np.median(p.ravel()[e]); got.append([(step(p) - step(R)) / light for p in P])
    return np.array(got), cut
def moved(q, d): return nd.distance_transform_edt(~q) <= d if d > 0 else nd.distance_transform_edt(q) > -d
def told(word, box, ref):
    a, cut = arcs(m, box, (cure, today, planted), ref); n = [arcs(moved(m, d), box, (cure,), ref)[0] for d in (-8, 8)]; n = np.concatenate([x[:, 0] for x in n if len(x)]); q = lambda v: (100 * np.median(v), 100 * np.quantile(np.abs(v), .9)); lim = max(15, 1.25 * q(n)[1])
    f = lambda v: '%6.1f %% median, %5.1f %% at 90 %% %s' % (*q(v), 'PASS' if abs(q(v)[0]) <= 5 and q(v)[1] <= lim else 'FAIL'); print('%s: %d arcs, %d dropped for a glint | cure %s | today along the same edge %s | the same edge moved 8 px in and out %.1f %%, %.1f %% | MUST FAIL, 8 %% added inside: %s' % (word, len(a), cut, f(a[:, 0]), f(a[:, 1]), *q(n), f(a[:, 2])) + ' | median size of a step: cure %.1f %%, today %.1f %%, edge moved %.1f %%' % (100 * np.median(np.abs(a[:, 0])), 100 * np.median(np.abs(a[:, 1])), 100 * np.median(np.abs(n))), flush=True)
if r.W == 'beetle':
    for p, (bx, k) in {'P1': ((4900, 3530, 4990, 3625), 84), 'P2': ((4560, 3775, 4615, 3840), 95)}.items(): told(p, (bx[0] - x0 - 60, bx[1] - y0 - 60, bx[2] - x0 + 60, bx[3] - y0 + 60), w.planes[k][..., 1].copy())
told('the whole window, reference cure 3', (300, 300, m.shape[1] - 300, m.shape[0] - 300), all_)
