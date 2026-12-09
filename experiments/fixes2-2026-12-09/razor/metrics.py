"""Chroma on the bevel: single exposures against the four-shot assembly, member agreement, lateral-CA
share, and planted controls on the same texture.

  python metrics.py <m1.npz> <out.json> [--groups 44,47,48,51] [--rois bevel_a,bevel_b,pla]
      [--sigma 2] [--plant-scale 1,2,4]

Per group and ROI (mask: the bevel band 30-150 photosites right of the cutting edge for bevel ROIs; the
whole crop for pla/body):
- chroma maps (ln R/G, ln B/G, mean over the mask removed) of each member alone (single exposure,
  normalised convolution, sigma photosites) and of the four-shot assembly smoothed by the same sigma
  (nominal, and with each member's measured residual compensated);
- rms chroma; the six member-pair correlations; the shared part sqrt(mean pair covariance) against
  the member-specific part (rms of pair differences / sqrt 2);
- lateral CA: least-squares fit of each four-shot chroma component on the green log-gradient
  (a translation of R or B against G); the fitted shift and the variance share it explains;
- plants, built from this group's own four-shot green (the real texture), white (neutral):
  N_k = neutral scene, members sampled at s_m + k x measured residual (cubic), Poisson-Gaussian noise
  at the A7CR's ISO 100 gain; C = the same with the measured mean single-member chroma painted on.
  Run through the same estimators. N must show low member agreement (else agreement cannot separate
  real colour from sampling); C must recover its painted chroma (else the estimator cannot see it).
"""
import argparse
import json
import os
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\sw\fix2-razor\audit')
import register  # noqa: E402
import rzlib  # noqa: E402

GAIN = 0.4040   # DN per electron, A7CR ISO 100 (common.GAIN_DN_PER_E)
READ = 1.334    # DN


def measure(cf, pattern, mask, sigma, residuals):
    singles = [rzlib.single_rgb(c, pattern, sigma) for c in cf]
    fs = rzlib.four_shot_rgb(cf, pattern, sigma=sigma)
    fsc = rzlib.four_shot_rgb(cf, pattern, sigma=sigma, residuals=residuals)
    ch_s = [rzlib.chroma(s, mask) for s in singles]
    ch_f = rzlib.chroma(fs, mask)
    ch_fc = rzlib.chroma(fsc, mask)
    pairs = [(i, j) for i in range(4) for j in range(i + 1, 4)]
    cors = [rzlib.corr(ch_s[i], ch_s[j], mask) for i, j in pairs]
    cov = []
    dif = []
    for i, j in pairs:
        for c in (0, 1):
            x, y = ch_s[i][c][mask], ch_s[j][c][mask]
            cov.append((x * y).mean())
            dif.append(((x - y) ** 2).mean() / 2)
    mean_single = (np.mean([c[0] for c in ch_s], 0), np.mean([c[1] for c in ch_s], 0))
    out = {
        'rms_single': [rzlib.chroma_rms(c, mask) for c in ch_s],
        'rms_four_shot': rzlib.chroma_rms(ch_f, mask),
        'rms_four_shot_comp': rzlib.chroma_rms(ch_fc, mask),
        'member_corr': cors,
        'member_corr_mean': float(np.mean(cors)),
        'shared_rms': float(np.sqrt(max(np.mean(cov) * 2, 0))),
        'member_specific_rms': float(np.sqrt(np.mean(dif) * 2)),
        'corr_four_shot_vs_mean_single': rzlib.corr(ch_f, mean_single, mask),
        'corr_four_shot_comp_vs_mean_single': rzlib.corr(ch_fc, mean_single, mask),
    }
    return out, mean_single, fs


def ca_fit(rgb_raw, mask, sigma):
    """Chroma of the four-shot assembly at sigma regressed on the gradient of ln G (photosites): a
    translation d of R (or B) against G gives ln(R/G) ~ d . grad ln G."""
    R, G, B = [ndimage.gaussian_filter(np.maximum(c, 1.0), sigma) for c in rgb_raw]
    lg = np.log(G)
    gy, gx = np.gradient(lg)
    res = {}
    for name, C in (('R', R), ('B', B)):
        y = np.log(C / G)[mask]
        y = y - y.mean()
        X = np.stack([gy[mask] - gy[mask].mean(), gx[mask] - gx[mask].mean()], 1)
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        r2 = 1 - ((y - X @ coef) ** 2).sum() / (y ** 2).sum()
        res[name] = {'shift_yx': coef.tolist(), 'r2': float(r2)}
    return res


def remosaic(scene_rgb, pattern, offsets, residuals, rng, level_scale=1.0):
    """scene_rgb: (3, H, W) linear DN on member 0's grid. Member k's photosite q sees p = q + s + r.
    -> four CFAs of shape (H, W) (border sites read 'nearest')."""
    H, W = scene_rgb.shape[1:]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    cfas = []
    for (sy, sx), (ry, rx) in zip(offsets, residuals):
        cm = rzlib.colour_masks((H, W), pattern)
        cfa = np.zeros((H, W), np.float64)
        coords = [yy + sy + ry, xx + sx + rx]
        for ci, cs in ((0, ('R',)), (1, ('G1', 'G2')), (2, ('B',))):
            v = ndimage.map_coordinates(scene_rgb[ci].astype(np.float64), coords, order=3, mode='nearest')
            for c in cs:
                cfa[cm[c]] = v[cm[c]]
        e = np.maximum(cfa, 0) / GAIN
        cfa = rng.poisson(e) * GAIN + rng.normal(0, READ, cfa.shape)
        cfas.append(cfa.astype(np.float32))
    return cfas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('npz')
    ap.add_argument('out')
    ap.add_argument('--groups', default='')
    ap.add_argument('--rois', default='bevel_a,bevel_b,pla')
    ap.add_argument('--sigma', type=float, default=2.0)
    ap.add_argument('--plant-scale', default='1,2,4')
    ap.add_argument('--no-plant', action='store_true')
    a = ap.parse_args()
    d = np.load(a.npz)
    pattern = [list(r) for r in d['pattern']]
    rois = json.loads(str(d['rois']))
    table = json.loads(str(d['table']))
    groups = [int(x) for x in a.groups.split(',')] if a.groups else [i for i, g in enumerate(table) if g['tier'] == 'base']
    rng = np.random.default_rng(20261209)
    results = []
    for roi in a.rois.split(','):
        t, l, h, w = rois[roi]
        if roi.startswith('bevel'):
            mask = rzlib.bevel_mask((h - 4, w - 4), t, l)
        else:
            mask = np.ones((h - 4, w - 4), bool)
        mask[:8] = mask[-8:] = False
        mask[:, :8] = mask[:, -8:] = False
        for gi in groups:
            g = table[gi]
            cf = [d['cfa_' + roi][gi, m] for m in range(4)]
            cl = [d['clip_' + roi][gi, m] for m in range(4)]
            reg = register.member_residuals(cf, cl, pattern)
            res = [(0.0, 0.0)] + [tuple(float(v) for v in np.mean([reg['global'][(m, c)] for c in ('G1', 'G2')], 0))
                                  for m in range(1, 4)]
            m, mean_single, _ = measure(cf, pattern, mask, a.sigma, res)
            raw = rzlib.four_shot_rgb(cf, pattern)
            m['ca_fit'] = ca_fit(raw, mask, a.sigma)
            m.update(roi=roi, gi=gi, plane=g['plane'], tier=g['tier'], shutter=g['shutter'], residuals=res,
                     level_g_median=float(np.median(raw[1][mask])), clip_frac=float(np.mean([c[2:-2, 2:-2][mask].mean() for c in cl])))
            print('%s g%d p%d %s %.3f s: rms single %s four-shot %.4f comp %.4f | member corr %.3f shared %.4f specific %.4f'
                  ' | 4s~single %.3f | CA R2 %.3f/%.3f' % (
                      roi, gi, g['plane'], g['tier'], g['shutter'], np.round(m['rms_single'], 4).tolist(),
                      m['rms_four_shot'], m['rms_four_shot_comp'], m['member_corr_mean'], m['shared_rms'],
                      m['member_specific_rms'], m['corr_four_shot_vs_mean_single'], m['ca_fit']['R']['r2'],
                      m['ca_fit']['B']['r2']), flush=True)
            if not a.no_plant:
                # the real texture, neutral: the four-shot green (full resolution), white
                G = raw[1]
                lv = [raw[i][mask].mean() / raw[1][mask].mean() for i in range(3)]   # the real channel levels
                plants = {}
                for k in [float(x) for x in a.plant_scale.split(',')] + [0.0]:
                    resk = [(ry * k, rx * k) for ry, rx in res]
                    scene = np.stack([G * lv[0], G, G * lv[2]])
                    pc = remosaic(scene, pattern, rzlib.A7CR_SEQUENCE, resk, rng)
                    pm, _, _ = measure(pc, pattern, rzlib_crop(mask), a.sigma, resk)
                    plants['neutral_x%g' % k] = pm
                    print('   plant neutral x%g: rms single %.4f four-shot %.4f comp %.4f | member corr %.3f' % (
                        k, np.mean(pm['rms_single']), pm['rms_four_shot'], pm['rms_four_shot_comp'], pm['member_corr_mean']), flush=True)
                # coloured plant: paint the measured mean single-member chroma (smoothed further by sigma)
                # onto the neutral texture; members at the measured residuals
                ca = ndimage.gaussian_filter(mean_single[0], a.sigma)
                cb = ndimage.gaussian_filter(mean_single[1], a.sigma)
                scene = np.stack([G * lv[0] * np.exp(ca), G, G * lv[2] * np.exp(cb)])
                pc = remosaic(scene, pattern, rzlib.A7CR_SEQUENCE, res, rng)
                mk2 = rzlib_crop(mask)
                pm, ms2, _ = measure(pc, pattern, mk2, a.sigma, res)
                painted = (ca[2:-2, 2:-2] - ca[2:-2, 2:-2][mk2].mean(), cb[2:-2, 2:-2] - cb[2:-2, 2:-2][mk2].mean())
                pm['painted_rms'] = rzlib.chroma_rms(painted, mk2)
                pm['recovered_corr_mean_single'] = rzlib.corr(ms2, painted, mk2)
                plants['coloured_x1'] = pm
                print('   plant coloured: painted rms %.4f, rms single %.4f four-shot %.4f | member corr %.3f | recovered corr %.3f' % (
                    pm['painted_rms'], np.mean(pm['rms_single']), pm['rms_four_shot'], pm['member_corr_mean'],
                    pm['recovered_corr_mean_single']), flush=True)
                m['plants'] = plants
            results.append(m)
    pathlib.Path(a.out).write_text(json.dumps(results, indent=1))


def rzlib_crop(mask):
    """A mask on the 2-px-cropped grid of the plants' scene (the plants' scene is the four-shot image,
    already cropped by 2, and the estimators crop 2 more)."""
    return mask[2:-2, 2:-2]


if __name__ == '__main__':
    main()
