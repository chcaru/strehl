"""Reviewer of restore-bright: width of thin bright structures in rendered linear masters.

  python -I thin.py <structures.json> <out.json> <tag> [<tag> ...]

structures.json: {name: {"roi": [y0, y1, x0, x1] in B5's grid, "dir": "v" | "h", "half": W}}.
"v": the structure runs roughly vertically; each row gives a horizontal profile. "h": each column a vertical profile.

Per render: the ROI is cut at the render's affine shift (geometry file, rounded to whole pixels, as the lane's crops),
divided per channel by its exposure scale against B5, and reduced to green (channel 1). Per row (or column): the
brightest point of the profile smoothed by a 3-tap box is the ridge; a Gaussian plus a linear background is fitted to
the unsmoothed profile within W px of it. Kept: fits with sigma 0.4-8 px, amplitude over 6 times the background's rms
on the profile's outer quarter, centre within 3 px of the ridge. Per fit: FWHM = 2.355 sigma, amplitude, integral =
amplitude * sigma * sqrt(2 pi), the edge (the mean of the steepest rise left of the centre and the steepest
fall right of it, over the amplitude, per px), and the undershoot: the lowest of the mean residual (data minus background) at 2.5-5
sigma either side, over the amplitude (a dark halo reads negative). Rows are matched across renders by their index
in the ROI (the ROIs are registered to whole pixels), and ratios are taken only on rows every render kept.

Fit-free check (the same rows): the second moment of the background-subtracted profile, clipped at zero, within
2.5 sigma_A of the ridge, where sigma_A is the first render's fitted sigma on that row.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy.optimize import curve_fit

SCR = pathlib.Path('C:/strehl-scratch/impl/review-restore')
GEOM = [pathlib.Path('C:/strehl-scratch/impl/wt/review-restore/experiments/frontier-impl-2026-12-10/pair/results'),
        pathlib.Path('C:/strehl-scratch/impl/wt/review-restore/experiments/frontier-impl-2026-12-10/restore-bright/results'),
        SCR / 'geom']


def geom(tag):
    for d in GEOM:
        p = d / ('%s.geom.json' % tag)
        if p.exists():
            return json.loads(p.read_text())
    raise FileNotFoundError(tag)


def shift_at(g, y, x):
    p = np.array([1.0, y, x])
    return float(p @ g['cy']), float(p @ g['cx'])


def model(x, c, b, a, m, s):
    return c + b * x + a * np.exp(-0.5 * ((x - m) / s) ** 2)


def fit_profile(p, half):
    n = len(p)
    sm = np.convolve(p, np.ones(3) / 3, 'same')
    k = int(np.argmax(sm[half:n - half])) + half
    x = np.arange(-half, half + 1, dtype=np.float64)
    y = p[k - half:k + half + 1].astype(np.float64)
    outer = np.r_[y[:half // 2], y[-(half // 2):]]
    c0 = float(np.median(outer))
    a0 = float(y[half] - c0)
    try:
        par, _ = curve_fit(model, x, y, p0=[c0, 0.0, a0, 0.0, 1.5], maxfev=4000)
    except (RuntimeError, ValueError):
        return None
    c, b, a, m, s = par
    s = abs(s)
    bg = c + b * x
    rms = float(np.std(outer - (c + b * np.r_[x[:half // 2], x[-(half // 2):]])))
    if not (0.4 <= s <= 8 and a > 6 * max(rms, 1e-9) and abs(m) <= 3):
        return None
    r = y - bg
    sides = []
    for sgn in (-1, 1):
        sel = (sgn * (x - m) >= 2.5 * s) & (sgn * (x - m) <= 5 * s)
        if sel.sum() >= 1:
            sides.append(float(r[sel].mean()))
    under = min(sides) / a if sides else float('nan')
    d = np.diff(y)
    left = d[:half + int(round(m))].max() if half + int(round(m)) > 0 else np.nan
    right = -d[half + int(round(m)):].min() if half + int(round(m)) < len(d) else np.nan
    edge = float(np.nanmean([left, right]) / a)
    return dict(k=k, m=float(m), sigma=float(s), fwhm=2.355 * float(s), amp=float(a), edge=edge,
                integral=float(a * s * np.sqrt(2 * np.pi)), under=under, x=x, r=r)


def second_moment(fit, sigma_ref):
    x, r = fit['x'], fit['r']
    sel = np.abs(x - fit['m']) <= 2.5 * sigma_ref
    w = np.clip(r[sel], 0, None)
    if w.sum() <= 0:
        return float('nan')
    mu = (w * x[sel]).sum() / w.sum()
    return float(np.sqrt((w * (x[sel] - mu) ** 2).sum() / w.sum()))


def main(spec_path, out_path, *tags):
    spec = json.loads(pathlib.Path(spec_path).read_text())
    res = {}
    for t in tags:
        m = tifffile.memmap(str(SCR / 'out' / t / 'master.tiff')) if False else tifffile.imread(
            str(SCR / 'out' / t / 'master.tiff'), maxworkers=4)
        g = geom(t)
        res[t] = {}
        for name, s in spec.items():
            y0, y1, x0, x1 = s['roi']
            sy, sx = shift_at(g, (y0 + y1) / 2, (x0 + x1) / 2)
            dy, dx = int(round(sy)), int(round(sx))
            crop = m[y0 + dy:y1 + dy, x0 + dx:x1 + dx, 1].astype(np.float32) / np.float32(g['scale'][1])
            if s['dir'] == 'h':
                crop = crop.T
            fits = [fit_profile(row, s['half']) for row in crop]
            res[t][name] = dict(origin=[y0 + dy, x0 + dx], fits=fits)
        del m
    out = {}
    for name in spec:
        ref = tags[0]
        rows = [i for i in range(len(res[ref][name]['fits'])) if all(res[t][name]['fits'][i] for t in tags)]
        o = dict(rows_kept=len(rows), rows=len(res[ref][name]['fits']), renders={})
        for t in tags:
            f = [res[t][name]['fits'][i] for i in rows]
            fa = [res[ref][name]['fits'][i] for i in rows]
            fw = np.array([q['fwhm'] for q in f])
            am = np.array([q['amp'] for q in f])
            it = np.array([q['integral'] for q in f])
            un = np.array([q['under'] for q in f])
            ed = np.array([q['edge'] for q in f])
            sm = np.array([second_moment(q, a['sigma']) for q, a in zip(f, fa)])
            o['renders'][t] = dict(
                origin=res[t][name]['origin'],
                fwhm_median=float(np.median(fw)), amp_median=float(np.median(am)),
                integral_median=float(np.median(it)), under_median=float(np.nanmedian(un)),
                under_p10=float(np.nanpercentile(un, 10)), moment_median=float(np.nanmedian(sm)),
                edge_median=float(np.nanmedian(ed)),
                fwhm_by_row=[round(float(v), 3) for v in fw])
            if t != ref:
                fr = fw / np.array([q['fwhm'] for q in fa])
                ar = am / np.array([q['amp'] for q in fa])
                ir = it / np.array([q['integral'] for q in fa])
                er = ed / np.array([q['edge'] for q in fa])
                rng = np.random.default_rng(1)
                boot = [np.median(fr[rng.integers(0, len(fr), len(fr))]) for _ in range(2000)]
                o['renders'][t].update(
                    fwhm_ratio_median=float(np.median(fr)),
                    fwhm_ratio_ci=[float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                    amp_ratio_median=float(np.median(ar)), integral_ratio_median=float(np.median(ir)),
                    edge_ratio_median=float(np.nanmedian(er)))
        out[name] = o
        print('==', name, 'rows kept %d of %d' % (o['rows_kept'], o['rows']))
        for t in tags:
            r = o['renders'][t]
            print('  %-10s fwhm %.2f px  amp %.4f  integral %.4f  edge %.3f/px  under %.3f (p10 %.3f)  moment %.2f%s' % (
                t, r['fwhm_median'], r['amp_median'], r['integral_median'], r['edge_median'], r['under_median'],
                r['under_p10'], r['moment_median'],
                '' if t == ref else '  | fwhm ratio %.3f [%.3f, %.3f] amp %.3f integral %.3f edge %.3f' % (
                    r['fwhm_ratio_median'], *r['fwhm_ratio_ci'], r['amp_ratio_median'],
                    r['integral_ratio_median'], r['edge_ratio_median'])))
    pathlib.Path(out_path).write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
