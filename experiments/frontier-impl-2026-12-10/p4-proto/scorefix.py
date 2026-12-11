"""Lane p4-proto: the prototype's score (ea.score_arm, fusion.md 3.9's unit) with the registration limit as a
parameter. The prototype accepted a pair's rigid shift only when |dy| and |dx| <= 1.0 px and otherwise scored
the unregistered difference; the exact assembly's planes sit at member 1's frame, the nominal assembly's at
the members' mean position, so the same pair can need more than 1 px in one arm and less in the other.
limit=None accepts any shift the phase correlation returns (it searches the whole 256 px window).
"""
import numpy as np

from common_p4 import ea


def pair_stats(imgs, pairs, limit):
    out = []
    for i, j in pairs:
        a, b = np.asarray(imgs[i], float), np.asarray(imgs[j], float)
        ga = a[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean()
        b = b * (ga / b[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean())
        raw = ea.power(a - b)
        dy, dx = ea.register(a, b)
        reg, sh = raw, (0.0, 0.0)
        if limit is None or (abs(dy) <= limit and abs(dx) <= limit):
            reg = ea.power(a - ea.shift_img(b, dy, dx))
            sh = (dy, dx)
        out.append(dict(level=float(ga), raw=raw, reg=reg, shift=sh))
    return out


def score(planes, tex, flat, pairs, limit):
    """-> registered reading per ring over all pairs (sum of numerators over sum of predictions), the
    per-pair readings, and the flat-tile noise at the textured tiles' median level."""
    F = {t: pair_stats([planes[g][t] for g in range(len(planes))], pairs, None) for t in flat}
    X = {t: pair_stats([planes[g][t] for g in range(len(planes))], pairs, limit) for t in tex}
    per_pair, num, den = [], 0, 0
    noise = []
    Lm = np.median([X[t][n]['level'] for t in tex for n in range(len(pairs))])
    for n, ij in enumerate(pairs):
        alpha, beta, shape = ea.fit_flat([(F[t][n]['level'], F[t][n]['raw']) for t in flat])
        sb = ea.band_mean(shape)
        p = sum((alpha * X[t][n]['level'] + beta) * sb for t in tex)
        q = sum(ea.band_mean(X[t][n]['reg']) for t in tex)
        per_pair.append((q / p).tolist())
        num, den = num + q, den + p
        noise.append((alpha * Lm + beta) * sb)
    return (num / den).tolist(), per_pair, np.mean(noise, 0).tolist()
