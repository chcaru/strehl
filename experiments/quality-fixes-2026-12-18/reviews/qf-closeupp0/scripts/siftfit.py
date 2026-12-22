"""Review of qf-closeupp0: the survey frames registered pair by pair by feature matching, with nothing from the engine.

    python -I siftfit.py <work dir of extract.py> <out npz> [spans=1,2,3,5,8] [coarse=16,24,32,48]

Every frame: square root of the green sum, divided by its own local mean (sigma 40 plane px), SIFT, the 6,000 strongest
features under 8 plane px ('fine': only structure in focus gives these), and 3,000 between 8 and 40 px ('coarse': still
there when the surface is out of focus, so frames far apart can be compared directly).
A pair: ratio test 0.8 both ways, RANSAC similarity (3 px fine, 6 px coarse), then a robust fit (soft L1) of scale,
rotation and shift to the inliers, about the frame's centre. No starting value: the match is made over the whole frame.
Written per pair: i, j, kind, ln scale, rotation, shift, inliers, median residual, the inliers' spread; and all inliers.
Lengths in half-resolution plane px (1 = 2 native px).
"""
import sys
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np
from scipy.optimize import least_squares

PW, PH = 4752, 3168


def feats(a):
    d, k = a
    cv2.setNumThreads(1)
    g = np.load('%s/g-%03d.npy' % (d, k)).astype(np.float32) - 64
    s = np.sqrt(np.maximum(g, 0) + 20)
    m = cv2.GaussianBlur(s, (0, 0), 40)
    v = np.clip(110 * s / (m + 1.5) , 0, 255).astype(np.uint8)
    p, D = cv2.SIFT_create(nfeatures=60000, contrastThreshold=0.03).detectAndCompute(v, None)
    P = np.array([q.pt for q in p], np.float32); S = np.array([q.size for q in p]); R = np.array([q.response for q in p])
    out = []
    for lo, hi, n in ((0, 8, 6000), (8, 40, 3000)):
        w = np.nonzero((S >= lo) & (S < hi))[0]
        w = w[np.argsort(-R[w])][:n]
        out.append((P[w], np.sqrt(D[w] / np.maximum(D[w].sum(1, keepdims=True), 1e-6)).astype(np.float32)))
    return out


def sim(x, y, p0):
    c = np.array([PW / 2, PH / 2])
    u, v = x - c, y - c
    def f(p):
        a, b = 1 + p[0] * 1e-3, p[1] * 1e-3
        return np.r_[a * u[:, 0] - b * u[:, 1] + p[2] - v[:, 0], b * u[:, 0] + a * u[:, 1] + p[3] - v[:, 1]]
    s = least_squares(f, p0, loss='soft_l1', f_scale=0.3)
    e = np.hypot(*f(s.x).reshape(2, -1))
    return s.x, e


F = None


def init(f):
    global F
    F = np.load(f, allow_pickle=True)['F']


def pair(a):
    i, j, kind = a
    cv2.setNumThreads(1)
    cv2.setRNGSeed(1)
    (pa, da), (pb, db) = F[i][kind], F[j][kind]
    bf = cv2.BFMatcher(cv2.NORM_L2)
    ab = {m[0].queryIdx: m[0].trainIdx for m in bf.knnMatch(da, db, k=2) if len(m) == 2 and m[0].distance < 0.8 * m[1].distance}
    ba = {m[0].queryIdx: m[0].trainIdx for m in bf.knnMatch(db, da, k=2) if len(m) == 2 and m[0].distance < 0.8 * m[1].distance}
    q = np.array([(x, y) for x, y in ab.items() if ba.get(y) == x])
    if len(q) < 12:
        return None
    x, y = pa[q[:, 0]].astype(float), pb[q[:, 1]].astype(float)
    M, inl = cv2.estimateAffinePartial2D(x, y, method=cv2.RANSAC, ransacReprojThreshold=6.0 if kind else 3.0, maxIters=5000, confidence=.999)
    if M is None or inl.sum() < 12:
        return None
    w = inl[:, 0] > 0
    x, y = x[w], y[w]
    c = np.array([PW / 2, PH / 2])
    t = M[:, :2] @ c + M[:, 2] - c
    p, e = sim(x, y, [(M[0, 0] - 1) * 1e3, M[1, 0] * 1e3, *t])
    return (i, j, kind, np.log(np.hypot(1 + p[0] * 1e-3, p[1] * 1e-3)), np.arctan2(p[1] * 1e-3, 1 + p[0] * 1e-3), p[2], p[3], len(x), np.median(e),
            x[:, 0].std(), x[:, 1].std(), len(q)), np.c_[x, y].astype(np.float32)


if __name__ == '__main__':
    d, out = sys.argv[1:3]
    o = dict(x.split('=') for x in sys.argv[3:])
    n = 141
    with ProcessPoolExecutor(8) as ex:
        f = list(ex.map(feats, [(d, k) for k in range(n)]))
    A = np.empty(n, object)
    for k in range(n):
        A[k] = f[k]
    np.savez(d + '/feats.npz', F=A)
    print('features fine / coarse, frames 0, 70, 140:', [(len(f[k][0][0]), len(f[k][1][0])) for k in (0, 70, 140)], flush=True)
    jobs = [(i, i + s, 0) for s in map(int, o.get('spans', '1,2,3,5,8').split(',')) for i in range(n - s)]
    jobs += [(i, i + s, 1) for s in map(int, o.get('coarse', '8,16,24,32,48').split(',')) for i in range(0, n - s, 2)]
    with ProcessPoolExecutor(8, initializer=init, initargs=(d + '/feats.npz',)) as ex:
        r = [x for x in ex.map(pair, jobs, chunksize=8)]
    r = [x for x in r if x]
    P = np.empty(len(r), object)
    for k in range(len(r)):
        P[k] = r[k][1]
    np.savez(out, pairs=np.array([x[0] for x in r]), pts=P)
    a = np.array([x[0] for x in r])
    for kind in (0, 1):
        for s in np.unique(a[a[:, 2] == kind, 1] - a[a[:, 2] == kind, 0]):
            q = (a[:, 2] == kind) & (a[:, 1] - a[:, 0] == s)
            print('coarse' if kind else 'fine', 'span', int(s), 'pairs', q.sum(), 'inliers median', np.median(a[q, 7]), 'of matches', np.median(a[q, 11]), 'residual median %.2f px' % np.median(a[q, 8]))
