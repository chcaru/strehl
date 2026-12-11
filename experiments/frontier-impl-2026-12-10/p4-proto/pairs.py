"""Lane p4-proto, step 2: the score pair by pair and tile by tile, with the registration the score applied.

  python -X faulthandler pairs.py <out.json> [--arms a,c] [--colours green,red] [--planes DIR] [--limit 1.0] [--match 1]

For every pair of groups (inside each block of ten, as the prototype scored) and every textured tile: the
rigid shift the score's registration finds between the two assembled tiles (unbounded), whether the
prototype's score accepted it (|dy| and |dx| <= limit, 1.0 in the prototype), and the ring power of the
difference after the accepted shift and after the unbounded one. The flat-tile noise prediction per pair
is the prototype's own (ea.fit_flat). Per pair the numerators and the prediction are stored, so any class
of pairs reproduces the prototype's aggregate (sum of numerators over sum of predictions).

--match 1 adds a third reading: after the registration, a plane-level transfer (anisotropic Gaussian, applied
to the sharper plane of the two along each axis) is fitted per pair and tile and the noise prediction is
carried through the same transfer. It removes differences of sharpness between whole planes (focus, blur in
an exposure) and leaves what an assembly adds that is not a transfer.
"""
import json
import multiprocessing as mp
import pathlib
import sys

import numpy as np

from common_p4 import ea, SCR


_fy = np.fft.fftfreq(ea.T)
FY2 = (_fy[:, None] * np.ones((1, ea.T))) ** 2
FX2 = (_fy[None, :] * np.ones((ea.T, 1))) ** 2
FIT_BAND = (ea.FRT >= 0.05) & (ea.FRT < 0.35)


def transfer(v):
    return np.exp(-2 * np.pi ** 2 * (v[0] * FY2 + v[1] * FX2))


def matched(a, b, noise):
    """Plane-level transfer matching (option --match): a smooth anisotropic Gaussian transfer, applied to
    whichever plane is sharper along each axis (never a sharpening), fitted to minimise the difference's
    power less its expected noise over 0.05-0.35 cycles/px. -> (difference power after matching, the
    noise prediction's factor per frequency, v (vy, vx) in px^2; v > 0 blurs b)."""
    from scipy.optimize import minimize
    w = lambda im: np.fft.fft2((im[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T] - im[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean()) * ea.HANN)
    FA, FB = w(a), w(b)

    def parts(v):
        va = np.minimum(v, 0) * -1
        vb = np.maximum(v, 0)
        Ha, Hb = transfer(va), transfer(vb)
        return Ha, Hb

    def obj(v):
        Ha, Hb = parts(v)
        d = np.abs(Ha * FA - Hb * FB) ** 2 / ea.HSUM - noise * (Ha ** 2 + Hb ** 2) / 2
        return float(d[FIT_BAND].sum())
    best = minimize(obj, np.zeros(2), method='Nelder-Mead', options={'xatol': 1e-3, 'fatol': 1e-6 * abs(obj(np.zeros(2))) + 1e-9})
    Ha, Hb = parts(best.x)
    return np.abs(Ha * FA - Hb * FB) ** 2 / ea.HSUM, (Ha ** 2 + Hb ** 2) / 2, best.x


def stats(a, b, limit, noise=None):
    ga = a[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean()
    b = b * (ga / b[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean())
    raw = ea.band_mean(ea.power(a - b))
    dy, dx = ea.register(a, b)
    ok = abs(dy) <= limit and abs(dx) <= limit
    bs = ea.shift_img(b, dy, dx)
    free = ea.band_mean(ea.power(a - bs))
    if noise is None:
        return float(ga), raw, free, (dy, dx), ok
    mp_, fac, v = matched(a, bs, noise)
    return float(ga), raw, free, (dy, dx), ok, ea.band_mean(mp_), fac, v


def one(args):
    arm, colour, pairs, tex, flat, pdir, limit, match = args
    ng = max(max(p) for p in pairs) + 1
    planes = [np.load(pathlib.Path(pdir) / ('g%02d-%s-%s.npy' % (g, arm, colour)), mmap_mode='r') for g in range(ng)]
    out = []
    for i, j in pairs:
        F = []
        for t in flat:
            a, b = np.asarray(planes[i][t], float), np.asarray(planes[j][t], float)
            ga = a[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean()
            b = b * (ga / b[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean())
            F.append((float(ga), ea.power(a - b)))
        alpha, beta, shape = ea.fit_flat(F)
        sb = ea.band_mean(shape)
        rec = {'i': i, 'j': j, 'tiles': []}
        num_acc, num_free, num_raw, pred = np.zeros(5), np.zeros(5), np.zeros(5), np.zeros(5)
        num_m, pred_m = np.zeros(5), np.zeros(5)
        for t in tex:
            a, b = np.asarray(planes[i][t], float), np.asarray(planes[j][t], float)
            L = a[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean()
            noise = (alpha * L + beta) * shape if match else None
            s = stats(a, b, limit, noise)
            L, raw, free, sh, ok = s[:5]
            p = (alpha * L + beta) * sb
            acc = free if ok else raw
            num_acc += acc
            num_free += free
            num_raw += raw
            pred += p
            tr = {'t': t, 'shift': sh, 'accepted': ok, 'acc': (acc / p).tolist(), 'free': (free / p).tolist()}
            if match:
                pm = ea.band_mean(noise * s[6])
                num_m += s[5]
                pred_m += pm
                tr.update(matched=(s[5] / pm).tolist(), v=[float(x) for x in s[7]])
            rec['tiles'].append(tr)
        rec.update(num_acc=num_acc.tolist(), num_free=num_free.tolist(), num_raw=num_raw.tolist(), pred=pred.tolist())
        if match:
            rec.update(num_matched=num_m.tolist(), pred_matched=pred_m.tolist())
        out.append(rec)
    return arm, colour, out


def main():
    a = sys.argv[1:]
    outp = a[0]
    opt = dict(zip(a[1::2], a[2::2]))
    arms = opt.get('--arms', 'a,c').split(',')
    colours = opt.get('--colours', 'green,red').split(',')
    pdir = opt.get('--planes', str(SCR / 'planes'))
    limit = float(opt.get('--limit', 1.0))
    match = opt.get('--match', '0') == '1'
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
    flat = [t for t, k in enumerate(meta['kind']) if k == 'flat']
    blocks = [list(range(0, 10)), list(range(10, 20)), list(range(20, 30))]
    pairs = [(i, j) for b in blocks for n, i in enumerate(b) for j in b[n + 1:]]
    jobs = [(arm, c, pairs, tex, flat, pdir, limit, match) for arm in arms for c in colours]
    res = {'bands': ea.BANDS, 'limit': limit, 'planes': pdir, 'match': match, 'arms': {}}
    with mp.Pool(min(8, len(jobs))) as pool:
        for arm, c, r in pool.imap_unordered(one, jobs):
            res['arms'][arm + '-' + c] = r
            print('scored', arm, c, flush=True)
    json.dump(res, open(outp, 'w'))


if __name__ == '__main__':
    main()
