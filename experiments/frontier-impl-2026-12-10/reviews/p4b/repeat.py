"""Review of p4b bar 6, question 3: detail that repeats. B5 and B6 are the same plan captured twice, minutes apart.
For one arm, the cross power of the two captures' masters counts only what both carry: the scene, and anything
the pipeline makes deterministically from it. Noise, and artefacts that depend on where the shots happened to land
(aliasing, the pull's phase, a group's own misplacement), do not repeat and average out of it.

  python repeat.py <B5 default> <B6 default> <B5 exact> <B6 exact> <out.json>

Tiles: 256 px every 192 px, level 5-60 % of the 99.9th percentile, the 60 with the most fine detail over level,
ranked on the mean of all four masters (no arm favoured). Per tile, the B6 tile is registered to the B5 tile
(phase correlation on luma, 1/50 px, Fourier shift) in each arm separately. Per channel and ring (0.05-0.15 /
0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px): repeat = Re sum F5 conj(F6); own = (|F5|^2 + |F6|^2) / 2;
not repeating = own - repeat. Reported: exact over default per tile, median; and each arm's share of its own power
that repeats. How it can be fooled: a deterministic artefact of the scene (a demosaic's colour leak, a halo of
the restoration) repeats and counts as detail; a misregistration between the captures lowers repeat in both arms
alike (registered per arm, so a residual favours neither).
"""
import json
import sys

import numpy as np
import tifffile
from skimage.registration import phase_cross_correlation

RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50)]
T, STEP, NT = 256, 192, 60
f1 = np.fft.fftfreq(T)
FR = np.hypot(f1[:, None], f1[None, :])
HANN = np.hanning(T)[:, None] * np.hanning(T)[None, :]
MASKS = [(FR >= lo) & (FR < hi) for lo, hi in RINGS]
FY, FX = f1[:, None] * np.ones((1, T)), f1[None, :] * np.ones((T, 1))


def load(p):
    return tifffile.imread(p).astype(np.float32)[..., :3]


def main(a5, a6, e5, e6, out):
    M = {k: load(p) for k, p in (('d5', a5), ('d6', a6), ('e5', e5), ('e6', e6))}
    lum = sum(m.mean(2) for m in M.values()) / 4
    h, w = lum.shape
    top = np.percentile(lum, 99.9)
    cand = []
    for y in range(64, h - T - 64 - 64, STEP):
        for x in range(64, w - T - 64 - 64, STEP):
            t = lum[y:y + T, x:x + T]
            lvl = float(t.mean())
            if not (0.05 * top <= lvl <= 0.6 * top):
                continue
            hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
            cand.append(((hp ** 2).mean() / lvl, y, x))
    cand.sort()
    tex = cand[-NT:]
    rows = {'d': [], 'e': []}
    shifts = {'d': [], 'e': []}
    for _, y, x in tex:
        for arm in 'de':
            A = M[arm + '5'][y:y + T, x:x + T].astype(np.float64)
            # B6 search window: the same place; a whole-pixel offset between captures is found by the correlation
            B = M[arm + '6'][y:y + T, x:x + T].astype(np.float64)
            la, lb = A.mean(2), B.mean(2)
            sh, _, _ = phase_cross_correlation((la - la.mean()) * HANN, (lb - lb.mean()) * HANN, upsample_factor=50,
                                               normalization=None)
            shifts[arm].append(sh)
            ph = np.exp(-2j * np.pi * (FY * sh[0] + FX * sh[1]))
            r = np.zeros((3, len(RINGS), 2))
            for c in range(3):
                a, b = A[..., c], B[..., c]
                ga = a.mean() / max(b.mean(), 1e-9)
                Fa = np.fft.fft2((a - a.mean()) * HANN)
                Fb = np.fft.fft2((np.fft.ifft2(np.fft.fft2(b * ga) * ph).real - b.mean() * ga) * HANN)
                for k, m in enumerate(MASKS):
                    rep = (Fa[m] * np.conj(Fb[m])).real.sum()
                    own = 0.5 * ((np.abs(Fa[m]) ** 2).sum() + (np.abs(Fb[m]) ** 2).sum())
                    r[c, k] = (rep, own)
            rows[arm].append(r)
    D, E = np.array(rows['d']), np.array(rows['e'])
    res = {'rings': RINGS, 'shift_px_median': {a: np.median(np.abs(np.array(s)), 0).tolist() for a, s in shifts.items()}}
    f = lambda v: ' / '.join('%.3f' % x for x in v)
    print('textured tiles %d; median |shift| B6 to B5: default %s, exact %s' % (len(tex), res['shift_px_median']['d'],
                                                                             res['shift_px_median']['e']))
    for c, ch in enumerate('RGB'):
        rep = np.median(E[:, c, :, 0] / D[:, c, :, 0], 0)
        nrep = np.median((E[:, c, :, 1] - E[:, c, :, 0]) / (D[:, c, :, 1] - D[:, c, :, 0]), 0)
        own = np.median(E[:, c, :, 1] / D[:, c, :, 1], 0)
        sd = np.median(D[:, c, :, 0] / D[:, c, :, 1], 0)
        se = np.median(E[:, c, :, 0] / E[:, c, :, 1], 0)
        res[ch] = {'repeat_exact_over_default': rep.tolist(), 'not_repeating_exact_over_default': nrep.tolist(),
                   'own_power_exact_over_default': own.tolist(), 'repeating_share_default': sd.tolist(),
                   'repeating_share_exact': se.tolist()}
        print('%s  repeating detail exact/default %s | own power %s | not repeating %s | share repeating: default %s, exact %s'
              % (ch, f(rep), f(own), f(nrep), f(sd), f(se)))
    json.dump(res, open(out, 'w'), indent=1)


if __name__ == '__main__':
    main(*sys.argv[1:6])
