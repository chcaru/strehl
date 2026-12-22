"""qf-unionnoise: how many planes hold the dark body's fine detail, and what averaging them would give.

    python -B focus.py choose <u lum.npy> <nits.json> <u result.depth.tif>        where the dark body lies in depth, union planes
    python -B focus.py gram <out.json> <u lum.npy> <nits.json> <u result.depth.tif> <centre plane> <half width> <plane>=<lum.npy> [...]

`gram`: single planes of the union, each drawn alone through the union's own placement, restoration off, so all lie on one grid and
no two share a photon. Blocks (32 px) of one light class whose depth is within `half width` planes of the centre. The covariance of
two different planes holds no noise, so the table of all pairs gives the detail each plane has in common with the others. A plane's
own variance less that is its noise. Every plane is brought to one light (noise.gain) first.

    s_i     detail of plane i that agrees with the best planes: the leading direction of the off-diagonal table
    n_i^2   noise variance of plane i

For weights w the picture's detail is sum(w s) / sum(w) against the best plane's s, its noise sqrt(sum(w^2 n^2)) / sum(w). Printed for one
plane, for a plain mean of 3, for the matched weights w = s / n^2 (the best a linear sum can do) at the union's step and at one
pass's step (every third plane), and the noise of the matched sum after scaling the detail back to the best plane's."""
import json
import sys

import cv2
import numpy as np
import tifffile

sys.dont_write_bytecode = True
import noise
N = noise.N


def setup(u, nits, depth):
    a = np.load(u)
    m = noise.med(a)
    cl = noise.classes(m, json.load(open(nits)))
    z = tifffile.TiffFile(depth).pages[0].asarray()
    z = cv2.resize(z, (m.shape[1], m.shape[0]), interpolation=cv2.INTER_AREA)
    return m, cl, z, noise.inside(a.shape) & (m > 0), a


def choose(u, nits, depth):
    m, cl, z, ok, a = setup(u, nits, depth)
    for n in ('0.4 to 1 nits', '1 to 3 nits', '3 to 10 nits'):
        h, e = np.histogram(z[cl[n] & ok], np.arange(0, 330, 15))
        print(n, 'blocks', int((cl[n] & ok).sum()), {int(x): int(y) for x, y in zip(e, h)})


def lead(G, D):
    """Leading direction of a table whose diagonal is not known: the diagonal is filled from the fit, over and over."""
    G = G.copy()
    np.fill_diagonal(G, np.maximum(0, np.array([(G[i, (i - 1) % len(G)] + G[i, (i + 1) % len(G)]) / 2 for i in range(len(G))])))
    for _ in range(300):
        w, v = np.linalg.eigh(G)
        s = v[:, -1] * max(w[-1], 0) ** .5
        s *= np.sign(s.sum())
        np.fill_diagonal(G, s ** 2)
    return s, w


def gram(out, u, nits, depth, centre, half, specs):
    m, cl, z, ok, a = setup(u, nits, depth)
    idx = [int(s.split('=')[0]) for s in specs]
    P = []
    for s in specs:
        v = np.load(s.split('=', 1)[1])
        P.append((v * noise.gain(a, v)))
    res = {}
    for bn, lo, hi in noise.FINE[:2]:
        H = [noise.blur(v, lo) - noise.blur(v, hi) for v in P]
        flat = noise.rsd(noise.blur(a, lo) - noise.blur(a, hi)) / np.maximum(m, 1e-9)
        for cn in ('0.4 to 1 nits', '1 to 3 nits', '3 to 10 nits', '10 to 30 nits'):
            k = cl[cn] & ok & (np.abs(z - centre) <= half)
            if k.sum() < 40:
                continue
            for gn, g in {'all': k, 'flatter half': k & (flat <= np.median(flat[k]))}.items():
                n = len(H)
                C = np.array([[float((noise.cov(H[i], H[j])[g] / m[g] ** 2).mean()) if j >= i else 0 for j in range(n)] for i in range(n)])
                C = C + np.triu(C, 1).T
                s, ev = lead(C, None)
                nv = np.maximum(np.diag(C) - s ** 2, 1e-12)
                best = s.max()

                def of(w):
                    w = np.asarray(w, float)
                    return 100 * (w ** 2 * nv).sum() ** .5 / w.sum(), (w * s).sum() / w.sum() / best
                b = int(np.argmax(s))
                w1 = np.eye(n)[b]
                sp = np.maximum(s, 0)
                step = np.array([(i - idx[b]) % 3 == 0 for i in idx])
                near3 = np.array([abs(i - idx[b]) <= 1 for i in idx])
                rec = {'blocks': int(g.sum()), 'planes': idx, 'detail, % of light': (100 * s).round(2).tolist(),
                       'noise, % of light': (100 * nv ** .5).round(2).tolist(), 'second direction over first': round(float(ev[-2] / ev[-1]), 3)}
                for name, w in (('one plane', w1), ('mean of 3 neighbours', near3), ('matched, step 45', sp / nv * step), ('matched, step 15', sp / nv)):
                    x, y = of(w)
                    rec[name] = {'noise': round(x, 2), 'detail kept': round(float(y), 3), 'noise at full detail': round(x / y, 2)}
                rec['planes\' worth, step 45'] = round(float((sp ** 2 * step).sum() / best ** 2), 2)
                rec['planes\' worth, step 15'] = round(float((sp ** 2).sum() / best ** 2), 2)
                res.setdefault(bn, {}).setdefault(cn, {})[gn] = rec
                print('\n%s, %s, %s' % (bn, cn, gn))
                for q, v in rec.items():
                    print('   %-28s %s' % (q, v))
    json.dump(res, open(out, 'w', newline='\n'), indent=1)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'choose':
        choose(*a[1:4])
    else:
        gram(a[1], a[2], a[3], a[4], float(a[5]), float(a[6]), a[7:])
