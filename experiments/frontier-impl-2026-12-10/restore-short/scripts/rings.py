"""Lane restore-short (a copy of reviews/restore-plan/measure.py, scratch path changed). Review of lane restore-gear: is the ceiling's "detail" detail? Flat-ROI control first, then a control that the
detail measure cannot tell a correct restoration from any linear lift, then edges (outline and glints).

  python measure.py <out.json> <base tag> <tag> ...

Masters: C:/strehl-scratch/impl/review-plan/out/<tag>/master.tiff (linear, float). All renders of one capture share
the frame. The base is the unrestored render the arms are judged against (rv-b5-C for the windows-first arms).

1. Tiles (256 px, the grid of the lane's `same`): classes from the base: subject = level over 0.08 of the 99th
   percentile tile level; textured = top tenth of 0.15-0.35 power over level squared; smooth = lowest third; ground =
   level at most 0.08 of the 99th percentile. Ring amplitude ratio sqrt(P_tag / P_base), R+G+B, rings 0.05-0.15 /
   0.15-0.25 / 0.25-0.35 / 0.35-0.50, median over tiles.
2. Controls on the base, before any arm: (a) white noise of a known sigma added: smooth tiles must read the
   predicted ratio; (b) a known blur: textured and smooth tiles read its transfer; (c) THE FOOLING CONTROL: a
   linear filter with no knowledge of the optics (1 + k (1 - Gaussian)), k chosen so that textured ring 3 reads the
   D arm's 1.22: it must read "detail" as high as D. A measure that a blind linear lift passes cannot say whether a
   lift is right.
3. Detail over noise per ring: textured ratio over smooth ratio (a linear gain cancels; a real gain of information
   would not).
4. Outline: the base's subject mask (luma over 0.08 of its 99th percentile, holes under 4 px closed); signed
   distance -8..+8 px; per distance, the median of (X - base) / local subject level (15 px mean inside). Undershoot
   outside = the 1st percentile at 1-3 px outside.
5. Glints (the lane's / restore-bright reviewer's finder on the base's green): radial profile 0..10 px of
   (X - bg) / (base peak - bg), median over glints; bg = the 8-12 px annulus of the base.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy.ndimage import binary_dilation, binary_erosion, distance_transform_edt, gaussian_filter, \
    maximum_filter, uniform_filter

OUT = pathlib.Path('C:/strehl-scratch/impl/restore-short/out')
GROUND_FRAC = 0.08
T = 256
f1 = np.fft.fftfreq(T)
FR = np.hypot(f1[:, None], f1[None, :])
RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50)]
MASKS = [(FR >= lo) & (FR < hi) for lo, hi in RINGS]
HANN = (np.hanning(T)[:, None] * np.hanning(T)[None, :]).astype(np.float32)


def master(tag):
    m = tifffile.imread(str(OUT / tag / 'master.tiff'), maxworkers=4)
    return np.ascontiguousarray(m[..., :3].astype(np.float32))


def grid(h, w):
    return [(y, x) for y in range(T, h - 2 * T, T) for x in range(T, w - 2 * T, T)]


def powers(img, pts):
    P = np.zeros((len(pts), len(RINGS)))
    lv = np.zeros(len(pts))
    for i, (y, x) in enumerate(pts):
        t = img[y:y + T, x:x + T]
        lv[i] = t.mean()
        for c in range(3):
            f = np.abs(np.fft.fft2((t[..., c] - t[..., c].mean()) * HANN)) ** 2
            for k, mk in enumerate(MASKS):
                P[i, k] += f[mk].sum()
    return P, lv


def ratio(P, P0, m):
    return [float(np.median(np.sqrt(P[m, k] / np.maximum(P0[m, k], 1e-30)))) for k in range(len(RINGS))]


def lift(img, k, s):
    out = np.empty_like(img)
    for c in range(3):
        p = img[..., c]
        out[..., c] = p + k * (p - gaussian_filter(p, s))
    return out


def outline_profile(base, X, s, dist, lvl):
    rows = []
    for d in range(-8, 9):
        m = dist == d
        if not m.any():
            continue
        v = (X[m] - base[m]) / np.maximum(lvl[m], 1e-6)
        rows.append((d, float(np.median(v)), float(np.percentile(v, 1)), float(np.percentile(v, 99))))
    return rows


yy, xx = np.mgrid[-12:13, -12:13]
RR = np.hypot(yy, xx)
BG = (RR >= 8) & (RR <= 12)


def glints(g):
    sm = uniform_filter(g, 3)
    subj = g[g > np.percentile(g, 50)]
    lvl = 0.25 * np.percentile(subj, 99.9)
    mx = maximum_filter(sm, 25)
    cand = np.argwhere((sm == mx) & (sm > lvl))
    h, w = g.shape
    cand = cand[(cand[:, 0] > 64) & (cand[:, 0] < h - 64) & (cand[:, 1] > 64) & (cand[:, 1] < w - 64)]
    keep = []
    for y, x in cand:
        win = g[y - 7:y + 8, x - 7:x + 8]
        if sm[y, x] >= 4 * np.median(win):
            keep.append((float(sm[y, x]), y, x))
    keep.sort(reverse=True)
    return [(y, x) for _, y, x in keep[:4000]]


def glint_profile(gb, gx, pts):
    prof = []
    for y, x in pts:
        wb = gb[y - 12:y + 13, x - 12:x + 13]
        wx = gx[y - 12:y + 13, x - 12:x + 13]
        bg = float(np.median(wb[BG]))
        pk = float(wb[12, 12] - bg)
        if pk <= 0:
            continue
        prof.append([float(np.mean(wx[(RR >= r - 0.5) & (RR < r + 0.5)]) - bg) / pk for r in range(0, 11)])
    prof = np.array(prof)
    return np.median(prof, axis=0).tolist(), np.percentile(prof, 10, axis=0).tolist(), len(prof)


def main(outp, base_tag, tags):
    res = {'base': base_tag}
    base = master(base_tag)
    h, w = base.shape[:2]
    pts = grid(h, w)
    P0, lv = powers(base, pts)
    top = np.percentile(lv, 99)
    subj = lv > GROUND_FRAC * top
    tex = P0[:, 1:3].sum(1) / np.maximum(lv, 1e-9) ** 2
    t33, t90 = np.percentile(tex[subj], [33.3, 90])
    cls = {'textured': subj & (tex >= t90), 'smooth': subj & (tex <= t33), 'ground': lv <= GROUND_FRAC * top}
    res['n'] = {k: int(v.sum()) for k, v in cls.items()}
    print('tiles', res['n'])

    # 2. Controls on the base.
    rng = np.random.default_rng(20261211)
    sm_level = float(np.median(lv[cls['smooth']]))
    sig = 0.02 * sm_level
    Pn, _ = powers(base + rng.normal(0, sig, base.shape).astype(np.float32), pts)
    noise_only = sig ** 2 * float((HANN.astype(np.float64) ** 2).sum()) * np.array([mk.sum() for mk in MASKS]) * 3
    pred = [float(np.median(np.sqrt(1 + noise_only[k] / np.maximum(P0[cls['smooth'], k], 1e-30))))
            for k in range(len(RINGS))]
    meas = ratio(Pn, P0, cls['smooth'])
    print('control a (noise %.3g on smooth tiles): measured %s, predicted %s' % (
        sig, ' '.join('%.3f' % v for v in meas), ' '.join('%.3f' % v for v in pred)))
    res['control_noise'] = dict(sigma=sig, measured=meas, predicted=pred)
    blur = np.stack([gaussian_filter(base[..., c], 0.8) for c in range(3)], -1)
    Pb, _ = powers(blur, pts)
    gpred = [float(np.exp(-2 * (np.pi * 0.8 * (lo + hi) / 2) ** 2)) for lo, hi in RINGS]
    res['control_blur'] = dict(textured=ratio(Pb, P0, cls['textured']), smooth=ratio(Pb, P0, cls['smooth']),
                               gauss_mid_ring=gpred)
    print('control b (Gaussian 0.8 px): textured %s smooth %s; Gaussian at ring centres %s' % (
        ' '.join('%.3f' % v for v in res['control_blur']['textured']),
        ' '.join('%.3f' % v for v in res['control_blur']['smooth']), ' '.join('%.3f' % v for v in gpred)))
    del blur, Pb, Pn
    fool = {}
    for k in (0.25, 0.4, 0.6):
        L = lift(base, k, 1.0)
        Pl, _ = powers(L, pts)
        fool[k] = dict(textured=ratio(Pl, P0, cls['textured']), smooth=ratio(Pl, P0, cls['smooth']))
        print('control c (blind lift 1 + %.2f (1 - G1.0)): textured %s smooth %s' % (
            k, ' '.join('%.3f' % v for v in fool[k]['textured']), ' '.join('%.3f' % v for v in fool[k]['smooth'])))
        del L
    res['control_fool'] = {str(k): v for k, v in fool.items()}

    # Outline geometry from the base.
    U = base.mean(2)
    topU = np.percentile(U[::4, ::4], 99)
    s = U > GROUND_FRAC * topU
    s = binary_erosion(binary_dilation(s, iterations=4), iterations=4)
    din = distance_transform_edt(s)
    dout = distance_transform_edt(~s)
    dist = np.where(s, -np.ceil(din - 0.5), np.ceil(dout - 0.5)).astype(int)
    num = uniform_filter(np.where(s, U, 0).astype(np.float32), 15)
    den = uniform_filter(s.astype(np.float32), 15)
    lvl = num / np.maximum(den, 1e-6)
    gb = base[..., 1].copy()
    gpts = glints(gb)
    print('glints', len(gpts))
    del base

    for tag in tags:
        X = master(tag)
        P, _ = powers(X, pts)
        r = {c: ratio(P, P0, m) for c, m in cls.items()}
        r['detail_over_noise'] = [a / b for a, b in zip(r['textured'], r['smooth'])]
        XU = X.mean(2)
        r['outline'] = outline_profile(U, XU, s, dist, lvl)
        r['glint_median'], r['glint_p10'], r['glints'] = glint_profile(gb, X[..., 1], gpts)
        res[tag] = r
        print('== %s over %s' % (tag, base_tag))
        for c in ('textured', 'smooth', 'ground', 'detail_over_noise'):
            print('  %-17s %s' % (c, ' '.join('%.3f' % v for v in r[c])))
        print('  outline d: median / p1 / p99 of (X - base) / level')
        print('   ' + ' '.join('%+d:%+.3f/%+.3f/%+.3f' % row for row in r['outline'] if -4 <= row[0] <= 6))
        print('  glint profile r=0..10 (median): %s' % ' '.join('%+.3f' % v for v in r['glint_median']))
        print('  glint profile r=0..10 (10th pc): %s' % ' '.join('%+.3f' % v for v in r['glint_p10']))
        del X, XU
    pathlib.Path(outp).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
