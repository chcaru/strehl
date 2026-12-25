"""The torn px at today's rims (rims.py's count): how many are IN the shots. A torn px of a picture is 'of a shot' where a plane within 3 of the px's own best plane has the same px torn in the same colour, light within 25 %.
Its own best plane: where green, 5 x 5 mean, of the picture and of the plane are nearest in the logarithm, of planes that carry a glint's core within 12 px.. simpler and stricter: over ALL planes, told apart: any plane; and the sharp plane of the nearest glint (+-1).
   python tornreal.py <window> <name>=<file> ..."""
import sys, pathlib, cv2, numpy as np, bench; from scipy import ndimage as nd; from rims_ import band; from orient import AT, grid
W = sys.argv[1]; REF = 'G:/strehl-work/qf-pitdiscs/ref/'; w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; t = np.load(REF + W + '-today.npy'); b = band(t, 684 if W == 'dragonfly' else 32); yy, xx = np.nonzero(b)
def tornc(v): return np.stack([(lambda x, m: (x < .5 * m - 10) | (x > 2 * m + 10))(np.ascontiguousarray(v[..., c]).astype('f4'), np.maximum(cv2.medianBlur(np.ascontiguousarray(v[..., c]).astype('f4'), 5), 20)) for c in range(3)], -1)
z = 'G:/strehl-work/qf-review-pitfit/out/' + W + '-shape/'; at = grid(np.load(z + 'at.npy')); T = grid(np.load(z + 'T.npy')); top = nd.maximum_filter(T, 9); hot = (T > 6000) & (T >= top * .999); _, i = nd.distance_transform_edt(~hot, return_indices=True); own = at[i[0], i[1]][yy, xx].astype(int)          # the plane of the nearest glint's top
P = {n: np.load(f, mmap_mode='r') for n, f in (a.split('=') for a in sys.argv[2:])}; V = {n: np.asarray(v[yy, xx]) for n, v in P.items()}; Q = {n: tornc(np.asarray(v))[yy, xx] for n, v in P.items()}; A = {n: np.zeros(q.shape, bool) for n, q in Q.items()}; O = {n: a.copy() for n, a in A.items()}; rate = 0
for q in range(len(w.frames)):
    p = np.asarray(w.planes[q]); a = tornc(p)[yy, xx]; v = p[yy, xx]; near = np.abs(own - q) <= 1; rate += a.any(1)[own == q].sum()
    for n in P: same = Q[n] & a & (np.abs(np.log((np.maximum(V[n], 0) + 20) / (np.maximum(v, 0) + 20))) < .25); A[n] |= same; O[n] |= same & near[:, None]
print(W, 'rim px %d; torn in the sharp plane of the nearest glint itself: %.2f %%' % (len(yy), 100 * rate / len(yy)))
for n in P: q = Q[n]; print('  %-12s torn px %.2f %%; of the torn values: in some shot as they stand %.2f, in the nearest glint\'s own shot (+-1) %.2f | torn values that no shot has: %.2f %% of the px' % (n, 100 * q.any(1).mean(), (A[n] & q).sum() / q.sum(), (O[n] & q).sum() / q.sum(), 100 * (q & ~A[n]).any(1).mean()), flush=True)
