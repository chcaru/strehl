"""Review qf-cutoff: the diffraction cutoff that the single RAWs' roll-off shape asks for, f/8 against f/11.

    python -I snr_model.py <out.json> <f800.npz> <f1100.npz>

Same tiles and pairs as `snr_ci.py`. Per aperture and pair kind, the per-bin signal-to-noise s(f) over
0.20-0.47 cycles/px is fitted, weighted by its bootstrap standard error, with
    s(f) = A f^-alpha [MTF_diff(f / fc) sinc f]^2 + floor
(the engine's single-wavelength model, plus a constant `floor` for pixel-tied pattern common to two RAWs of one
sensor; floor fitted, or fixed at 0), on a grid of fc (0.25-0.70, step 0.004) and alpha (0-4, step 0.1), A and
floor by linear least squares. The control is physics: one stop between f/8 and f/11 makes fc(f/8) / fc(f/11)
= sqrt(2) = 1.414 (nominal), whatever the object. A profile of chi-square over fc gives each fit's interval
(delta chi-square under 1 and under 4).
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bandlib as bl  # noqa: E402

out = sys.argv[1]
rng = np.random.default_rng(3)
B = np.arange(20, 47)
f = bl.CENTRES[B]
fcs = 0.25 + 0.004 * np.arange(113)
alphas = 0.1 * np.arange(41)
rep = {}
for src in sys.argv[2:]:
    d = np.load(src)
    adj, rr, maxes = d['adj'], d['rr'], d['maxes']
    T = adj.shape[1]
    SEL = slice(10, 20)
    ok = (maxes[0, :-1] < 15000) & (maxes[0, 1:] < 15000)
    pw = np.where(ok, adj[:-1, :, 0, SEL].mean(-1), -np.inf)
    best = np.argmax(pw, axis=0)
    ar = np.arange(T)
    has = np.isfinite(pw[best, ar]) & (maxes[1, best, ar] < 15000)
    xa = adj[best, ar]
    c, nz = xa[:, 0, SEL].mean(-1), (0.5 * (xa[:, 1, SEL] + xa[:, 2, SEL]) - xa[:, 0, SEL]).mean(-1)
    idx = np.where(has & (c / np.maximum(nz, 1e-30) >= 1.0))[0]
    name = pathlib.Path(src).stem
    rep[name] = {}
    for label, x in (('rr', rr[best, ar]), ('adj', xa)):
        def snr(i):
            m = x[i].mean(0)
            return m[0, B] / np.maximum(0.5 * (m[1, B] + m[2, B]) - m[0, B], 1e-30)
        s = snr(idx)
        se = np.std([snr(rng.choice(idx, len(idx))) for _ in range(300)], axis=0)
        w = 1.0 / np.maximum(se, 1e-6)
        for floor_free in (True, False):
            chi = np.full((len(fcs), len(alphas)), np.inf)
            for i, fc in enumerate(fcs):
                base = (bl.mtf_diffraction(f / fc) * np.sinc(f)) ** 2
                for j, a in enumerate(alphas):
                    m = f ** (-a) * base
                    cols = [m, np.ones_like(m)] if floor_free else [m]
                    X = np.stack(cols, 1) * w[:, None]
                    coef, *_ = np.linalg.lstsq(X, s * w, rcond=None)
                    if coef[0] <= 0:
                        continue
                    chi[i, j] = float(((X @ coef - s * w) ** 2).sum())
            prof = chi.min(1)
            i0 = int(np.argmin(prof))
            j0 = int(np.argmin(chi[i0]))
            within1 = fcs[prof <= prof[i0] + 1.0]
            within4 = fcs[prof <= prof[i0] + 4.0]
            key = '%s floor=%s' % (label, 'fitted' if floor_free else '0')
            rep[name][key] = {'tiles': int(len(idx)), 'fc': float(fcs[i0]), 'alpha': float(alphas[j0]),
                              'chi2': float(prof[i0]), 'bins': int(len(B)),
                              'fc_dchi2_1': [float(within1.min()), float(within1.max())],
                              'fc_dchi2_4': [float(within4.min()), float(within4.max())],
                              'chi2_at': {('%.3f' % v): float(prof[np.argmin(np.abs(fcs - v))])
                                          for v in (0.30, 0.32, 0.428, 0.460, 0.49)}}
            r = rep[name][key]
            print('%-6s %-18s fc %.3f [%.3f-%.3f; %.3f-%.3f] alpha %.1f chi2 %.1f/%d  chi2(0.428) %.1f chi2(0.460) %.1f'
                  % (name, key, r['fc'], *r['fc_dchi2_1'], *r['fc_dchi2_4'], r['alpha'], r['chi2'], len(B),
                     r['chi2_at']['0.428'], r['chi2_at']['0.460']), flush=True)
json.dump(rep, open(out, 'w'), indent=1)
