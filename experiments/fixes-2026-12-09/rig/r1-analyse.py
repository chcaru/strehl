"""R1: the aperture sweeps on the matte target at closest focus, read with the audit's shared unit.

  python r1-analyse.py <r1.json> <reduced root> <classes.json> <out.json> [--ref f56a] [--edges edge1,edge2]

Inputs: r1.json (night.py r1: per arm label, folder, f_number, iso, shutter_s), the reductions
<root>/<label>/NNNN.npz (reduce.py: pair_cross / pair_auto per 256 px tile and band B1 0.06-0.15,
B2 0.15-0.30, B3 0.30-0.50 cy/px; clip_frac; member residuals; edge crops), and classes.json
({"pla": [[top, left, height, width], ...], "razor": [...]} in active-area photosites; a tile belongs
to a class when it lies wholly inside one of its rectangles).

Per arm, per tile and band: signal S = the real cross power of the two assembled greens (noise-free in
expectation), noise N = auto - cross. Through focus: a Gaussian plus constant fitted to S over every
group without a clipped sample (centre bounded to the sweep, width 2 steps to 60 steps). A tile counts
when its B2 fit peaks at least two steps inside the sweep, with peak above 8x one group's B2 noise.
Peak per band, two readings: (a) the fitted peak (A + c); (b) the mean of S over the three groups
nearest the B2 peak (chosen on B2, read in every band; no per-band selection). Paired over tiles valid
in both arms: ratio of each arm to the reference arm (median and a 400-sample bootstrap over tiles);
best-focus shift per band (median of z0 differences, units). SNR of one group at the peak, S / N.

Edges: for each edge crop the slanted-edge MTF (edge.py) of the mean of the two assembled greens, per
group; the group nearest the fitted peak of MTF(0.2 cy/px) through focus, averaged with its two
neighbours; MTF at 0.1-0.5, MTF50, N_eff upper bound (sigma held 0); the pair fit (shared sigma, N in
the arms' ratio) for arms of equal exposure time.
"""
import argparse
import json
import pathlib
import sys

import numpy as np
from scipy import optimize

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import edge  # noqa: E402

GUESS = {}
T = 256
BN = ('B1', 'B2', 'B3')


def gauss(zz, A, z0, W, c):
    return A * np.exp(-4 * np.log(2) * (zz - z0) ** 2 / W ** 2) + c


def fit(z, y, valid, step):
    zz, yy = z[valid], y[valid]
    if len(zz) < 8:
        return None
    sm = np.convolve(np.pad(yy, 2, mode='edge'), np.ones(5) / 5, mode='valid')
    k = int(np.argmax(sm))
    p0 = [max(sm[k] - np.median(yy), 1e-12), zz[k], 10 * step, float(np.median(yy[:3]))]
    lo = [0, z.min(), 2 * step, -abs(yy).max() - 1e-12]
    hi = [10 * abs(yy).max() + 1e-12, z.max(), 60 * step, abs(yy).max() + 1e-12]
    p0 = [min(max(v, l + 1e-15), h - 1e-15) for v, l, h in zip(p0, lo, hi)]
    try:
        p, _ = optimize.curve_fit(gauss, zz, yy, p0=p0, bounds=(lo, hi), maxfev=4000)
        return p
    except Exception:  # noqa: BLE001
        return None


def load_arm(root, label):
    d = pathlib.Path(root) / label
    G = json.load(open(d / 'groups.json'))
    recs = []
    for i, g in enumerate(G):
        f = d / ('%04d.npz' % i)
        if not f.exists():
            continue
        z = np.load(f)
        recs.append({'i': i, 'z': float(g['target'] if g.get('target') is not None else g['focus'][0]),
                     'S': z['pair_cross'], 'AU': z['pair_auto'], 'L': z['pair_level'], 'CF': z['clip_frac'], 'res': z['res_global'],
                     'crops': {k: z[k] for k in z.files if k.startswith('crop_') or k.startswith('clip_')}})
    recs.sort(key=lambda r: (r['z'], r['i']))
    return recs


def class_mask(classes, name, ny, nx):
    m = np.zeros((ny, nx), bool)
    spec = classes.get(name)
    if isinstance(spec, dict):  # a band along a line: tile centres within `half` px of x = slope y + c
        for j in range(ny):
            for i in range(nx):
                yc, xc = (j + 0.5) * T, (i + 0.5) * T
                m[j, i] = abs(xc - (spec['slope'] * yc + spec['c'])) <= spec['half']
        return m
    for (t, l, h, w) in classes.get(name, []):
        for j in range(ny):
            for i in range(nx):
                if j * T >= t and (j + 1) * T <= t + h and i * T >= l and (i + 1) * T <= l + w:
                    m[j, i] = True
    return m


def arm_tiles(recs):
    z = np.array([r['z'] for r in recs])
    S = np.stack([r['S'] for r in recs])
    N = np.stack([r['AU'] for r in recs]) - S
    CF = np.stack([r['CF'] for r in recs])
    step = float(np.median(np.diff(np.unique(z)))) if len(np.unique(z)) > 1 else 6.0
    F, ny, nx, nb = S.shape
    fits = np.full((ny, nx, nb, 4), np.nan)
    for j in range(ny):
        for i in range(nx):
            V = CF[:, j, i] == 0
            for b in range(nb):
                p = fit(z, S[:, j, i, b], V, step)
                if p is not None:
                    fits[j, i, b] = p
    noise1 = np.median(N, 0)  # one group's noise power per tile and band
    A2, Z2 = fits[..., 1, 0], fits[..., 1, 1]
    ok = np.isfinite(A2) & (A2 > 8 * noise1[..., 1]) & (Z2 > z.min() + 2 * step) & (Z2 < z.max() - 2 * step)
    # (b): mean of S over the three groups nearest the B2 peak (unclipped)
    near = np.full((ny, nx, nb), np.nan)
    snr = np.full((ny, nx, nb), np.nan)
    for j, i in zip(*np.nonzero(ok)):
        d = np.abs(z - Z2[j, i]) + np.where(CF[:, j, i] > 0, 1e9, 0)
        k = np.argsort(d)[:3]
        if d[k].max() > 3 * step:
            ok[j, i] = False
            continue
        near[j, i] = S[k, j, i].mean(0)
        snr[j, i] = S[k, j, i].mean(0) / np.maximum(N[k, j, i].mean(0), 1e-30)
    peak = fits[..., 0] + fits[..., 3]
    level = np.median(np.stack([r['L'] for r in recs]), 0)
    return {'level': level, 'z': z, 'step': step, 'fits': fits, 'ok': ok, 'near': near, 'peak': peak, 'snr': snr, 'noise1': noise1,
            'res_rms': float(np.sqrt(np.mean(np.stack([r['res'] for r in recs]) ** 2)))}


def boot_ratio(a, b, rng, n=400):
    r = a / b
    med = float(np.median(r))
    bs = [np.median(r[rng.integers(0, len(r), len(r))]) for _ in range(n)]
    return med, float(np.std(bs))


def edge_series(recs, name, guess=None):
    rows = []
    for r in recs:
        ka, kb = 'crop_%s_a' % name, 'crop_%s_b' % name
        if ka not in r['crops']:
            return None
        img = 0.5 * (r['crops'][ka] + r['crops'][kb])
        e = edge.edge_mtf(img, r['crops'].get('clip_%s' % name), guess)
        if not e['ok'] or e['contrast'] < 0.2 or e['line_resid_px'] > 1.0 or not (0.7 < np.interp(0.05, e['f'], e['mtf']) < 1.3):
            rows.append(None)  # not a clean straight edge in this crop and group
            continue
        rows.append(e)
    return rows


def edge_best(recs, rows):
    z = np.array([r['z'] for r in recs])
    m2 = np.array([np.interp(0.2, e['f'], e['mtf']) if e else np.nan for e in rows])
    v = np.isfinite(m2)
    step = float(np.median(np.diff(np.unique(z))))
    p = fit(z, np.nan_to_num(m2), v, step)
    zc = p[1] if p is not None else z[np.nanargmax(m2)]
    k = np.argsort(np.abs(z - zc) + np.where(v, 0, 1e9))[:3]
    f = rows[k[0]]['f']
    mt = np.mean([rows[q]['mtf'] for q in k], 0)
    r = {'f': f, 'mtf': mt}
    out = {'z_best': float(zc), 'groups': [int(q) for q in k], 'mtf_at': edge.mtf_at(r), 'mtf50': edge.mtf50(r),
           'neff_upper': edge.fit_mtf(f, mt, sigma_free=False)['neff'], 'angle_deg': rows[k[0]]['angle_deg'],
           'contrast': rows[k[0]]['contrast'], 'levels': rows[k[0]]['levels'], 'clip_share': rows[k[0]]['clip_share'],
           'line_resid_px': rows[k[0]]['line_resid_px'],
           'through_focus_mtf02': [[float(a), float(b)] for a, b in zip(z, m2)]}
    return out, f, mt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('r1')
    ap.add_argument('root')
    ap.add_argument('classes')
    ap.add_argument('out')
    ap.add_argument('--ref', default='f56a')
    ap.add_argument('--edges', default='')
    ap.add_argument('--labels', default='')
    ap.add_argument('--edge-guess', default='')
    a = ap.parse_args()
    if a.edge_guess:
        for k, v in json.load(open(a.edge_guess)).items():
            GUESS[k] = (v['slope'], v['x_at_top'])
    runs = json.load(open(a.r1))['runs']
    if a.labels:
        want = a.labels.split(',')
        runs = [r for r in runs if r['label'] in want]
    classes = json.load(open(a.classes))
    rng = np.random.default_rng(0)
    arms = {}
    for r in runs:
        recs = load_arm(a.root, r['label'])
        if not recs:
            continue
        arms[r['label']] = {'run': r, 'recs': recs, 't': arm_tiles(recs)}
        t = arms[r['label']]['t']
        print(r['label'], 'groups', len(recs), 'tiles ok', int(t['ok'].sum()), 'member rms %.3f px' % t['res_rms'], flush=True)
    ref = arms[a.ref]['t']
    ny, nx = ref['ok'].shape
    out = {'ref': a.ref, 'arms': {}}
    for cname in [k for k in classes] + ['all']:
        cm = np.ones((ny, nx), bool) if cname == 'all' else class_mask(classes, cname, ny, nx)
        for lab, arm in arms.items():
            t = arm['t']
            both = t['ok'] & ref['ok'] & cm
            row = {'tiles': int(both.sum()), 'f_number': arm['run']['f_number'], 'iso': arm['run']['iso'],
                   'shutter_s': arm['run']['shutter_s']}
            if both.sum() >= 5:
                # mean level over the same tiles, against the reference arm: exposures matched only to
                # the camera's shutter steps and nominal f-numbers; contrast ratio = power ratio / level ratio^2
                lr = float(t['level'][both].sum() / ref['level'][both].sum())
                row['level_ratio'] = round(lr, 4)
                for b, bn in enumerate(BN):
                    for kind in ('peak', 'near'):
                        x, y = t[kind][..., b][both], ref[kind][..., b][both]
                        good = (x > 0) & (y > 0)
                        if good.sum() >= 5:
                            m, se = boot_ratio(x[good], y[good], rng)
                            row['%s_%s_ratio' % (bn, kind)] = [round(m, 4), round(se, 4)]
                    # ratio of sums over tiles (per-tile ratios of noisy B3 are biased up; see the dry check)
                    x, y = t['near'][..., b][both], ref['near'][..., b][both]
                    bs = []
                    for _ in range(400):
                        q = rng.integers(0, len(x), len(x))
                        bs.append(x[q].sum() / y[q].sum())
                    row['%s_sum_ratio' % bn] = [round(float(x.sum() / y.sum()), 4), round(float(np.std(bs)), 4)]
                    row['%s_contrast_sum_ratio' % bn] = round(float(x.sum() / y.sum()) / lr ** 2, 4)
                    dz = (t['fits'][..., b, 1] - ref['fits'][..., b, 1])[both]
                    dz = dz[np.isfinite(dz)]
                    if len(dz):
                        md = float(np.median(dz))
                        row['%s_shift_units' % bn] = [round(md, 2), round(1.2533 * 1.4826 * float(np.median(np.abs(dz - md))) / np.sqrt(len(dz)), 2)]
                    row['%s_width_units' % bn] = round(float(np.nanmedian(t['fits'][..., b, 2][both])), 1)
                    row['%s_snr_one_group' % bn] = round(float(np.nanmedian(t['snr'][..., b][both])), 3)
                    row['%s_signal_near' % bn] = float(np.nanmedian(t['near'][..., b][both]))
            out['arms'].setdefault(lab, {})[cname] = row
    # edges
    out['edges'] = {}
    names = [n for n in a.edges.split(',') if n]
    mt_by = {}
    for lab, arm in arms.items():
        for n in names:
            rows = edge_series(arm['recs'], n, GUESS.get(n))
            if rows is None or not any(rows):
                continue
            res, f, mt = edge_best(arm['recs'], rows)
            out['edges'].setdefault(lab, {})[n] = res
            mt_by[(lab, n)] = (f, mt)
            print(lab, n, 'z %.0f' % res['z_best'], 'MTF', res['mtf_at'], 'MTF50', res['mtf50'], 'N_eff<=%.1f' % res['neff_upper'], flush=True)
    # pair fits: arms of equal shutter and different aperture
    out['edge_pairs'] = []
    labs = list(arms)
    for i, la in enumerate(labs):
        for lb in labs[i + 1:]:
            ra, rb = arms[la]['run'], arms[lb]['run']
            if abs(ra['shutter_s'] - rb['shutter_s']) > 1e-6 or ra['f_number'] == rb['f_number']:
                continue
            for n in names:
                if (la, n) in mt_by and (lb, n) in mt_by:
                    f, m1 = mt_by[(la, n)]
                    _, m2 = mt_by[(lb, n)]
                    fp = edge.fit_pair(f, m1, m2, rb['f_number'] / ra['f_number'])
                    out['edge_pairs'].append({'a': la, 'b': lb, 'edge': n, **fp})
                    print('pair', la, lb, n, fp, flush=True)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1))
    for lab, d in out['arms'].items():
        for cname, row in d.items():
            print(lab, cname, json.dumps({k: v for k, v in row.items() if 'ratio' in k or 'shift' in k or k == 'tiles'}))


if __name__ == '__main__':
    main()
