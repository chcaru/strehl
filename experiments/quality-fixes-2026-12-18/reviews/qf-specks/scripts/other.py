"""qf-review-specks: another pass of the same subject as the witness for a list of sites.

    python -I other.py <capture> <other capture> <run with groups json> <out npz> <sites npy> [<sites npy> ...]

sites: rows (plane, shot, x, y, ...) of the first capture. For each plane with sites, the two planes of the other pass
whose focus lies nearest. The two pictures are laid over each other by a similarity fitted to phase correlation of 256 px
tiles of the half-size green picture (difference of blurs); tiles over 1.5 px from the fit are dropped and it is fitted
again. Kept per site, plane and shot: 21 x 21 sites round the place, centred on the site's own colour."""
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap

FA, FB = (cap.CAPS.get(a, a) for a in sys.argv[1:3])
OFFS = cap.offsets(sys.argv[3])
L = [np.load(a)[:, :4].astype(int) for a in sys.argv[5:]]
S = np.concatenate(L)
SRC = np.repeat(np.arange(len(L)), [len(a) for a in L])
A, B = cap.tiers(FA)[0], cap.tiers(FB)[0]
oa, ob = sorted(A), sorted(B)
fa, fb = np.array([A[p]['focus'] for p in oa], float), np.array([B[p]['focus'] for p in ob], float)
print('focus of planes 0, 1, 2: first pass %s, other %s' % (fa[:3], fb[:3]))
HW, PART = 10, 256


def green(a):
    g = (a[0::2, 1::2].astype(np.float32) + a[1::2, 0::2]) / 2
    g = np.sqrt(np.maximum(g, 0) + 4)
    return cv2.GaussianBlur(g, (0, 0), 1.2) - cv2.GaussianBlur(g, (0, 0), 12)


WIN = cv2.createHanningWindow((PART, PART), cv2.CV_32F)


def fit(ga, gb):
    P, D, w = [], [], []
    for y in range(64, ga.shape[0] - PART - 64, 280):
        for x in range(64, ga.shape[1] - PART - 64, 280):
            t = ga[y:y + PART, x:x + PART]
            if t.std() < .35:
                continue
            (dx, dy), r = cv2.phaseCorrelate(t, gb[y:y + PART, x:x + PART], WIN)
            if r > .08 and np.hypot(dx, dy) < 40:
                P.append(complex(x + PART / 2, y + PART / 2))
                D.append(complex(dx, dy))
                w.append(r)
    P, D, w = np.array(P), np.array(D), np.array(w)
    k = np.ones(len(P), bool)
    m = np.median(D.real) + 1j * np.median(D.imag) if len(P) else 0
    k = abs(D - m) < 8 if len(P) else k
    for _ in range(5):
        if k.sum() < 6:
            return None
        G = np.c_[P[k], np.ones(k.sum())] * w[k, None]
        a, b = np.linalg.lstsq(G, D[k] * w[k], rcond=None)[0]
        res = abs(D - a * P - b)
        k = res < max(.75, 2.5 * np.median(res[k]))
    return a, b, int(k.sum()), 2 * float(np.median(res[k]))


V = np.full((len(S), 2, 4, 2 * HW + 1, 2 * HW + 1), -32768, np.int16)
log = []
pool = ThreadPoolExecutor(4)
for p in sorted(set(S[:, 0])):
    if p not in OFFS:
        continue
    o = OFFS[p][0] or cap.OFF
    q2 = np.argsort(abs(fb - fa[p]))[:2]
    fr = list(pool.map(lambda j: cap.decode(*j), [(FA, A[oa[p]]['files'][0])] + [(FB, B[ob[q]]['files'][k]) for q in q2 for k in range(4)]))
    ga = green(fr[0])
    for n, q in enumerate(q2):
        f = fit(ga, green(fr[1 + 4 * n]))
        log.append((p, q, *([np.nan] * 5 if f is None else [f[2], f[3], abs(1 + f[0]) - 1, 2 * f[1].real, 2 * f[1].imag])))
        if f is None:
            continue
        for i in np.nonzero(S[:, 0] == p)[0]:
            _, m, x, y = S[i]
            z = complex((x - o[m][0]) / 2, (y - o[m][1]) / 2)
            z = 2 * (z + f[0] * z + f[1])
            for k in range(4):
                a, b = z.real + cap.OFF[k][0], z.imag + cap.OFF[k][1]
                cx, cy = x % 2 + 2 * round((a - x % 2) / 2), y % 2 + 2 * round((b - y % 2) / 2)
                if HW <= cx < cap.W - HW and HW <= cy < cap.H - HW:
                    V[i, n, k] = fr[1 + 4 * n + k][cy - HW:cy + HW + 1, cx - HW:cx + HW + 1]
    print(np.round(log[-2], 5).tolist(), np.round(log[-1], 5).tolist(), flush=True)
np.savez(sys.argv[4], v=V, sites=S, src=SRC, log=np.array(log, float))
