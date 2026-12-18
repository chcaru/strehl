"""Lane qh-shadow, test 1: a denoiser told the variance against the same denoiser blind, at matched loss of real
detail, scored against the repeat set's truth.

    python eval_dn.py <render dir> <out.json> <input tag> <k groups> y,x ...

Truth: t12x-mean (12 groups of the repeat set, disjoint from the input). Input: a k-group mean of other groups
(p1a-mean = group 2, p2a-mean = groups 2 and 3). Both rendered alike (restoration off). The input is registered
onto the truth (reg.fit), crops of 384 px at the given truth coordinates.

The noise model (variance = a G + b per channel, G the green level: under the colour carry red and blue are green
plus a smoothed difference, so their noise follows green's level) and the noise's spectral shape are measured on a third pair
(p6a-mean against p6b-mean, groups 1-6 and 11-16; P(a - b) x 6 / 2), on flat tiles of the whole frame, so the
model is not fitted on the crops it is scored on. The variance given to the denoiser for a k-group input is the
model's over k.

Scores on 32 px tiles of each crop, classed by the TRUTH (luminance and texture, never by the noise read):
- signal kept, band 0.06-0.15 / 0.15-0.30 / 0.30-0.43 on textured tiles: cross(D, T) / cross(X, T) (noise in X is
  independent of T, so the ratio is the real detail the denoiser leaves; it can be fooled upward by a denoiser that
  correlates its error with the truth, which none here does);
- noise left: [P(D - T) - P_T] / [P(X - T) - P_T] by band on the dark tiles and on all flat tiles, P_T the truth's
  own noise (model / 12);
- for each method the strength kappa is swept; the comparison is made at equal signal kept.
"""
import json
import os
import sys

import numpy as np

import denoise as DN
import reg
import shadow as S

R, out, tag, k = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
specs = [tuple(int(v) for v in s.split(',')) for s in sys.argv[5:]]
mp = lambda t: S.master(os.path.join(R, t, 'master.tiff'))  # noqa: E731
T_ = mp('t12x-mean')
X_ = mp(tag)
fx = reg.fit(T_, X_)
A_, B_ = mp('p6a-mean'), mp('p6b-mean')
fa, fb = reg.fit(T_, A_), reg.fit(T_, B_)
print('registration', tag, round(fx['rms'], 3), 'p6a', round(fa['rms'], 3), 'p6b', round(fb['rms'], 3), flush=True)

# ---- the model, on a third pair, whole frame, flat tiles
lev, var, spec = [], [], []
fr = np.fft.fftfreq(32)
F32 = np.hypot(fr[:, None], fr[None, :])
for y in range(256, 6000, 160):
    for x in range(256, 9200, 160):
        t = S.crop(T_, y, x, 32)
        tl = S.lum(t)
        if tl.mean() < 0.002:
            continue
        if S.band_power(tl, 0.06, 0.30) > 0.02 * tl.mean() ** 2:  # flat tiles only
            continue
        d = (reg.aligned_crop(A_, fa, y, x, 32) - reg.aligned_crop(B_, fb, y, x, 32)) * np.sqrt(6 / 2)
        lev.append(np.repeat(t[..., 1].mean(), 3))  # green's level: carried red and blue hold green's noise
        var.append(d.reshape(-1, 3).var(0))
        dd = S.lum(d) - S.lum(d).mean()
        win = S.hann2(32)
        spec.append(np.abs(np.fft.fft2(dd * win)) ** 2 / (win ** 2).sum())
lev, var = np.array(lev), np.array(var)
model = []
for c in range(3):
    A = np.c_[lev[:, c], np.ones(len(lev))]
    w = 1 / np.maximum(lev[:, c], 1e-3)
    coef = np.linalg.lstsq(A * w[:, None], var[:, c] * w, rcond=None)[0]
    model.append((float(max(coef[0], 1e-9)), float(max(coef[1], 1e-12))))
spec = np.median(np.array(spec) / np.array([s.mean() for s in spec])[:, None, None], axis=0)
rad = np.round(F32 * 32).astype(int)
prof = np.bincount(rad.ravel(), spec.ravel()) / np.bincount(rad.ravel())
pf = np.arange(len(prof)) / 32.0


def shape_of_f(f):
    return np.interp(f, pf, prof / prof[1:12].mean())


print('model a, b per channel (single group):', model, 'tiles', len(lev), flush=True)
print('noise shape (relative power by ring /32):', np.round(prof[:17] / prof[1:12].mean(), 2).tolist(), flush=True)

# ---- the arms
KAP = {'wiener': [0.5, 1.0, 1.5, 2.0, 3.0], 'nlm': [0.4, 0.6, 0.8, 1.0, 1.3]}
results = {}
BANDS3 = [(0.06, 0.15), (0.15, 0.30), (0.30, 0.43)]
crops = []
for (y, x) in specs:
    t = S.crop(T_, y, x, 384)
    xin = reg.aligned_crop(X_, fx, y, x, 384)
    crops.append((y, x, t, xin))


def tiles(t):
    for ty in range(0, t.shape[0], 32):
        for tx in range(0, t.shape[1], 32):
            yield ty, tx


def texture_cut(Tt):
    v = []
    for ty, tx in tiles(Tt):
        tt = S.lum(Tt[ty:ty + 32, tx:tx + 32])
        v.append(S.band_power(tt, 0.06, 0.30) / max(tt.mean(), 1e-6) ** 2)
    return float(np.median(v))


def score(D, X, Tt):
    """Per tile class (dark: truth luminance 0.004-0.03; bright: over 0.03; textured / flat: the truth's relative
    band power over / under its median): real detail kept and noise left, by band."""
    acc = {}
    cut = texture_cut(Tt)
    for c in range(3):
        a, b = model[c]
        for ty, tx in tiles(Tt):
            tt = Tt[ty:ty + 32, tx:tx + 32, c]
            dd = D[ty:ty + 32, tx:tx + 32, c]
            xx = X[ty:ty + 32, tx:tx + 32, c]
            tl = S.lum(Tt[ty:ty + 32, tx:tx + 32])
            lv = tl.mean()
            texr = S.band_power(tl, 0.06, 0.30) / max(lv, 1e-6) ** 2
            PT = (a * max(Tt[ty:ty + 32, tx:tx + 32, 1].mean(), 0) + b) / 12.0
            if lv < 0.004:
                continue
            cls = [('dark ' if lv < 0.03 else 'bright ') + ('textured' if texr >= cut else 'flat')]
            for lo, hi in BANDS3:
                bk = '%.2f' % lo
                for cl in cls:
                    e = acc.setdefault(cl, {})
                    if True:
                        e.setdefault('cxD' + bk, []).append(S.band_cross(dd, tt, lo, hi))
                        e.setdefault('cxX' + bk, []).append(S.band_cross(xx, tt, lo, hi))
                    e.setdefault('nD' + bk, []).append(S.band_power(dd - tt, lo, hi) - PT * 1.0)
                    e.setdefault('nX' + bk, []).append(S.band_power(xx - tt, lo, hi) - PT * 1.0)
    res = {}
    for cl, e in acc.items():
        r = dict(n=len(e['nD0.06']))
        for lo, hi in BANDS3:
            bk = '%.2f' % lo
            if 'cxD' + bk in e:
                r['kept' + bk] = float(np.sum(e['cxD' + bk]) / np.sum(e['cxX' + bk]))
            r['noise_left' + bk] = float(np.sum(e['nD' + bk]) / np.sum(e['nX' + bk]))
        res[cl] = r
    return res


def run(method, told, kap):
    Ds, Xs, Ts = [], [], []
    for (y, x, t, xin) in crops:
        D = np.empty_like(xin)
        for c in range(3):
            a, b = model[c]
            xc = xin[..., c]
            if method == 'wiener':
                if told:
                    from scipy.ndimage import gaussian_filter
                    nmap = (a * np.maximum(gaussian_filter(xin[..., 1], 2.0), 0) + b) / k
                else:
                    s = DN.mad_sigma(xc)
                    nmap = np.full_like(xc, s * s)
                D[..., c] = DN.wiener(xc, nmap, shape_of_f, kap)
            else:
                D[..., c] = DN.nlm(xc, a / k, b / k, kap, told, level=xin[..., 1])
        Ds.append(D)
        Xs.append(xin)
        Ts.append(t)
    return np.concatenate(Ds, 1), np.concatenate(Xs, 1), np.concatenate(Ts, 1)


allres = []
for method in ('wiener', 'nlm'):
    for told in (True, False):
        for kap in KAP[method]:
            D, X, Tt = run(method, told, kap)
            # score crop by crop then pool: concatenate along x keeps tiles inside each crop (384 = 12 x 32)
            sc = score(D, X, Tt)
            row = dict(method=method, told=told, kappa=kap, scores=sc)
            allres.append(row)
            line = '%-6s %-5s k=%.1f' % (method, 'told' if told else 'blind', kap)
            for cl in ('dark textured', 'dark flat', 'bright textured', 'bright flat'):
                e = sc.get(cl, {})
                line += ' | %s kept %s left %s' % (cl.replace('textured', 'tex'), ' '.join(
                    '%.3f' % e.get('kept%.2f' % lo, np.nan) for lo, _ in BANDS3[:2]), ' '.join(
                    '%.2f' % e.get('noise_left%.2f' % lo, np.nan) for lo, _ in BANDS3))
            print(line, flush=True)
classes = {cl: v['n'] for cl, v in allres[0]['scores'].items()}
with open(out, 'w') as f:
    json.dump(dict(input=tag, k=k, crops=specs, model=model, shape=prof.tolist(), classes=classes,
                   reg=fx, results=allres), f, indent=1)
print('classes (tiles x channels):', classes)
