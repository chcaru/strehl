"""Gain model: B1/B2/B3 kept by one four-shot group against base exposure (+k stops), per subject.

  python gain_model.py <results dir of the audit capture lane> <out json>

Inputs are the audit's per-tile references (signal S and noise N per band, tile level L in DN, one
base group at the tile's in-focus plane). Model (DERIVED from the injected A7CR model, ISO 100):

* Noise in contrast units is var / L^2 per sample: model part n(L) = (g L + r^2) / L^2 (g = 0.404
  DN/e, r = 1.334 DN), scaled to the band by the white-noise bin count, exactly as the audit's
  ``noise_model_check.py``. The measured N splits into the model part and an excess
  max(N - model, 0) (misregistration, G1/G2 imbalance: unshared signal that more photons do not
  remove). At +k stops: N_k = model(2^k L) + excess. Two bounds are reported: ``excess fixed``
  (conservative) and ``all noise scales`` (optimistic).
* Signal S is unchanged by more light. More time also blurs by sway inside the exposure: a power
  factor m(T) applied to S. Closest focus: fitted to the audit's MEASURED 1 s / 1/4 s B3 ratio 0.53
  (vertical blur, Gaussian, variance a*T (random walk) or (v*T)^2 (drift)); life size: m = 1 up
  to 1 s (MEASURED 0.1 s / 1 s = 1.000 / 1.005 in B1 / B2), beyond 1 s UNVERIFIED (assumed 1).
* "Kept" = m * S' / (S' + N_k) with S' = m S and m = m(T) / m(T0) relative to the measured base T0: the fraction of the frozen, noiseless signal power a
  Wiener-weighted estimate delivers (the audit's S/(S+N) with the motion factor in front).
* "Averaged": the same with the noise divided by the tile's n_groups in the band (the groups within
  half the band's through-focus width: what a merge could average, the audit's DERIVED row).
Reported: medians over in-focus subject tiles, all tones and the darkest third, for k = 0..4.
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import bands  # noqa: E402
import common  # noqa: E402

KS = [0, 1, 2, 3, 4]
SUBJECTS = {'butterfly-f8': ('life', 1.0), 'scarab': ('life', 2.5), 'weevil-life': ('life', 0.25),
            'weevil-close': ('close', 0.25)}
BAND_EDGES = [(0.06, 0.15), (0.15, 0.30), (0.30, 0.50)]


def vertical_mtf2_band(sig2, band):
    """Band-average (area-weighted over the annulus) of exp(-4 pi^2 fy^2 sig2)."""
    lo, hi = BAND_EDGES[band]
    f = np.linspace(lo, hi, 200)
    th = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    F, TH = np.meshgrid(f, th)
    fy = F * np.sin(TH)
    w = F
    return float((np.exp(-4 * np.pi ** 2 * fy ** 2 * sig2) * w).sum() / w.sum())


def fit_sway(band=2, target=0.53):
    """Closest focus: blur variance law fitted to m(1 s) / m(1/4 s) in one band (MEASURED: B3 0.53,
    placebo 0.76; B2 0.71, placebo 0.985, the review lane's preferred fit)."""
    out = {}
    for law in ('random_walk', 'drift', 'random_walk_B2', 'drift_B2'):
        if law.endswith('_B2'):
            band_, target_ = 1, 0.71
        else:
            band_, target_ = band, target
        def ratio(a):
            s1 = a
            s4 = a * 0.25 if law.startswith('random_walk') else a * 0.25 ** 2
            return vertical_mtf2_band(s1, band_) / vertical_mtf2_band(s4, band_)
        lo, hi = 1e-4, 5.0
        for _ in range(60):
            mid = (lo * hi) ** 0.5
            if ratio(mid) > target_:
                lo = mid
            else:
                hi = mid
        a = (lo * hi) ** 0.5
        s1 = a
        s4 = a * 0.25 if law.startswith('random_walk') else a * 0.0625
        out[law] = {'a_px2': a,
                    'ratio_1s_over_quarter_B1_B2_B3 (measured 0.87 / 0.71 / 0.53)': [vertical_mtf2_band(s1, b) / vertical_mtf2_band(s4, b) for b in range(3)],
                    'm_quarter_s_B1_B2_B3': [vertical_mtf2_band(s4, b) for b in range(3)]}
    return out


def m_of_t(law, a, t, band):
    if law is None:
        return 1.0
    s2 = a * t if law.startswith('random_walk') else a * t * t
    return vertical_mtf2_band(s2, band)


def main():
    src = pathlib.Path(sys.argv[1])
    sway = fit_sway()
    s = bands._setup(256, 1.0)
    nb = np.bincount(s['band'].ravel()[s['band'].ravel() >= 0], minlength=3)
    res = {'schema': 'exposure-gain-model-1', 'sway_fit_closest_focus': sway, 'ks': KS, 'subjects': {}}

    def model_noise(L):
        return ((common.GAIN_DN_PER_E * L + common.READ_DN ** 2) / L ** 2)[:, None] * nb[None, :] / 256 ** 2

    for name, (where, t0) in SUBJECTS.items():
        ref = json.load(open(src / ('%s-reference.json' % name)))
        L = np.array([t['level_DN'] for t in ref['tiles']], dtype=np.float64)
        S = np.clip(np.array([t['signal'] for t in ref['tiles']], dtype=np.float64), 0, None)
        N = np.array([t['noise'] for t in ref['tiles']], dtype=np.float64)
        ng = np.array([t['n_groups'] for t in ref['tiles']], dtype=np.float64).clip(1, None)
        mod0 = model_noise(L)
        excess = np.clip(N - mod0, 0, None)
        dark = L <= np.percentile(L, 100 / 3)
        sub = {'tiles': int(L.size), 'base_s': t0, 'measured_over_model_median': [float(np.median(N[:, b] / mod0[:, b])) for b in range(3)], 'rows': []}
        laws = [None] if where == 'life' else ['random_walk', 'drift', 'random_walk_B2', 'drift_B2']
        for k in KS:
            Lk = L * 2.0 ** k
            modk = model_noise(Lk)
            row = {'k': k}
            for bound, Nk in (('excess_fixed', modk + excess), ('all_scales', N * modk / mod0)):
                for how in ('light', 'time'):
                    for law in (laws if how == 'time' else [None]):
                        key = '%s/%s%s' % (bound, how, '' if law is None else '/' + law)
                        kept = []
                        kept_dark = []
                        kept_avg = []
                        kept_avg_dark = []
                        for b in range(3):
                            if how == 'time' and law is not None:
                                a = sway[law]['a_px2']
                                m = m_of_t(law, a, t0 * 2.0 ** k, b) / m_of_t(law, a, t0, b)
                            else:
                                m = 1.0
                            Sp = m * S[:, b]
                            kp = m * Sp / (Sp + Nk[:, b])
                            kept.append(float(np.median(kp)))
                            kept_dark.append(float(np.median(kp[dark])))
                            ka = m * Sp / (Sp + Nk[:, b] / ng[:, b])
                            kept_avg.append(float(np.median(ka)))
                            kept_avg_dark.append(float(np.median(ka[dark])))
                        row[key] = {'all': kept, 'dark_third': kept_dark,
                                    'averaged_all': kept_avg, 'averaged_dark_third': kept_avg_dark}
            sub['rows'].append(row)
        res['subjects'][name] = sub
    pathlib.Path(sys.argv[2]).write_text(json.dumps(res, indent=1))
    print(json.dumps(sway, indent=1))
    for name, sub in res['subjects'].items():
        print(name, 'tiles', sub['tiles'], 'base', sub['base_s'], 's; noise/model', ['%.2f' % x for x in sub['measured_over_model_median']])
        for row in sub['rows']:
            parts = []
            for key, v in row.items():
                if key == 'k':
                    continue
                parts.append('%s B3 %.2f dark %.2f avg %.2f avgdark %.2f' % (key, v['all'][2], v['dark_third'][2], v['averaged_all'][2], v['averaged_dark_third'][2]))
            print('  +%d' % row['k'], ' | '.join(parts))


if __name__ == '__main__':
    main()
