"""What a form costs in small real things and in calm and busy places of the two beetles.    python -B small.py <tag> [name of the crop sheet]    on the card, under render.py cmd

PLACES by a rule fixed before any arm was read: a grid of 96 px cells, 80 px in from the border, no cell within 150 px of a place this record shows. Fine contrast of today's fold in the
cell; the ten cells with the least that are lit (over 40 DN) are 'calm', the ten with the most are 'busy'. Figures: rms of the change against the haze rule alone in % of the light; and
noise: the same fold of planes with their own noise added once more, rms of the difference, over that of the haze rule.
SMALL REAL THINGS: parts of 6 to 400 px that stand over their surround (Gauss 1 px less Gauss 5 px, over the light, above 0.12) in the haze rule's picture, and that some captured plane
shows: 0.7 of that contrast at the same px, the same shape (r of the contrast over the part and 4 px round it at least 0.8) and no more light than 1.3 times the picture's there. Bright
and dark ones apart. Light kept = the part's mean contrast in the arm over that in the rule's. The planes choose what is real, not the arms. SAID OPENLY: the first run asked for
the contrast only. Its worst losses were rims of spread light, with rings in the plane (crops/not-real.png), so the last two conditions were added after that look. The losses are
written out (stage/small-<tag>.npz) for smallsheet.py."""
import json
import sys

import numpy as np
from scipy import ndimage as ndi

import choice
import fold
import stage

tag = sys.argv[1]
S = fold.opened(tag)
RCF = stage.RCF
F, F5 = stage.FL, stage.F5
A = {'today': {}, 'rule cf': RCF, 'cf + floor': RCF | dict(floor=F), 'cf + F5': RCF | dict(floor=F5), 'cf + F5 far 8': RCF | dict(floor=F5, far=('depth', 8)),
     'cf, held': RCF | dict(hold=('depth', 0, 4)), 'cf, least held': RCF | dict(hold=('depth', 0, 4), floorheld=1), 'cf + F5, least held': RCF | dict(floor=F5, hold=('depth', 0, 4), floorheld=1),
     'cf, near 8': RCF | dict(near={k: ('depth', 0, 8) for k in (0, 1)})}
if 'next' in sys.argv:
    A = {n: choice.SETS['three'][n] for n in ('today', 'rule cf', 'cf from 1', 'cf 1, sure', 'cf 1, sure, F5', 'all, foreign .03', 'all, foreign .1')}
maps = stage.depth(S)
g = {n: fold.picture(v, 1) for n, v in fold.fold(S, A, maps)[0].items()}


class Noisy:
    def __init__(s, S):
        s.__dict__.update(S.__dict__)
        s.S, s.device, s.blend = S, S.device, S.blend

    def raw(s, j):
        v = s.S.raw(j)
        v[:12] += np.random.default_rng(7000 + j).standard_normal(v[:12].shape, np.float32) * np.sqrt(np.maximum(v[12], 0))
        return v


noisy = {n: fold.picture(v, 1) for n, v in fold.fold(Noisy(S), A, maps)[0].items()}
con = lambda u: (ndi.gaussian_filter(u, 1) - ndi.gaussian_filter(u, 5)) / np.maximum(ndi.gaussian_filter(u, 5), 8)      # noqa: E731
H, W = g['today'].shape
shown = [(9503 - uy - 2 * S.x, ux - 2 * S.y) for ux, uy in stage.PLACES.get(tag[:2], {}).values()]
light = ndi.gaussian_filter(g['today'], 6)
t = con(g['today'])
cells = [(float(t[y:y + 96, x:x + 96].std()), y, x) for y in range(80, H - 176, 96) for x in range(80, W - 176, 96)
         if np.median(light[y:y + 96, x:x + 96]) > 40 and all(np.hypot(y + 48 - b, x + 48 - a) > 150 for a, b in shown)]
cells.sort()
print(tag, 'cells', len(cells), 'arms:', ', '.join(A))
for kind, L in (('calm', cells[:10]), ('busy', cells[-10:])):
    for n in A:
        o = []
        for _, y, x in L:
            c = np.s_[y:y + 96, x:x + 96]
            base = g['rule cf'][c]
            nz = lambda q: float(np.sqrt(np.mean(((noisy[q] - g[q])[c] / np.maximum(light[c], 8)) ** 2)))      # noqa: E731
            o.append((100 * float(np.sqrt(np.mean(((g[n][c] - base) / np.maximum(light[c], 8)) ** 2))), nz(n) / max(nz('rule cf'), 1e-9)))
        o = np.array(o)
        print('  %s %-14s change %% of light: median %5.2f most %6.2f | noise over the rule\'s: median %.2f most %.2f' % (kind, n, np.median(o[:, 0]), o[:, 0].max(), np.median(o[:, 1]), o[:, 1].max()))
pick = 'all, foreign .1' if 'mirror' in sys.argv else 'rule cf'          # mirror: the things of the new form's picture, so that what the rule loses is counted the same way
b = con(g[pick])
parts = []
for sign in (1, -1):
    lab, _ = ndi.label(sign * b > .12)
    lab[:80], lab[-80:], lab[:, :80], lab[:, -80:] = 0, 0, 0, 0
    n = np.bincount(lab.ravel())
    ids = [i for i in range(1, len(n)) if 6 <= n[i] <= 400]
    new = np.zeros(len(n), int)
    new[ids] = np.arange(1, len(ids) + 1)
    parts.append((sign, new[lab], len(ids)))
top = [np.zeros(n + 1) - 9. for _, _, n in parts]
best = [np.zeros(n + 1, int) for _, _, n in parts]
wide = []
for sign, lab, n in parts:
    d, ix = ndi.distance_transform_edt(lab == 0, return_indices=True)
    wide.append(np.where(d <= 4, lab[tuple(ix)], 0))
own = ndi.gaussian_filter(g[pick], 5)


class On:
    """Means over the parts of a label map, on the px that belong to one."""

    def __init__(s, lab, n):
        s.at, s.n = np.flatnonzero(lab), n + 1
        s.lab = lab.ravel()[s.at]
        s.c = np.bincount(s.lab, minlength=n + 1).clip(1)

    def take(s, v):
        return v.ravel()[s.at].astype(np.float64)

    def __call__(s, v):
        return np.bincount(s.lab, v, minlength=s.n) / s.c


def r_of(a, b, s):
    a, b = s.take(a), s.take(b)
    ma, mb = s(a), s(b)
    return (s(a * b) - ma * mb) / np.sqrt(np.maximum((s(a * a) - ma ** 2) * (s(b * b) - mb ** 2), 1e-20))


on = [(On(lab, n), On(w, n)) for (_, lab, n), w in zip(parts, wide)]
for j in range(S.n):
    q = fold.picture(S.raw(j)[:12], 1)
    q, bright = con(q), ndi.gaussian_filter(q, 5) / np.maximum(own, 8)
    for i, (sign, lab, n) in enumerate(parts):
        o, w = on[i]
        v = sign * o(o.take(q))
        v[0] = -9
        m = (v > top[i]) & (r_of(q, b, w) >= .8) & (o(o.take(bright)) <= 1.3)
        top[i][m], best[i][m] = v[m], j
dep = np.kron(maps['depth'].cpu().numpy(), np.ones((2, 2)))[:H, :W]
crops = {}
for i, (sign, lab, n) in enumerate(parts):
    ix = np.arange(1, n + 1)
    base = sign * ndi.mean(b, lab, ix)
    real = top[i][1:] >= .7 * base
    far = np.abs(best[i][1:] - ndi.mean(dep, lab, ix)) > 8
    print('  %s things: %d, real by the planes %d, of these over 8 planes from the coarse depth %d' % ('bright' if sign > 0 else 'dark', n, real.sum(), (real & far).sum()))
    for a in A:
        k = sign * ndi.mean(con(g[a]), lab, ix) / base
        f = lambda s: 'under 0.9: %4d (%4.1f %%), under 0.7: %4d (%4.1f %%)' % ((k[s] < .9).sum(), 100 * (k[s] < .9).mean(), (k[s] < .7).sum(), 100 * (k[s] < .7).mean()) if s.any() else '-'      # noqa: E731
        print('    %-14s all real: %s | far ones: %s' % (a, f(real), f(real & far)))
        if a in ('cf + F5', 'all, foreign .1'):
            w = [q for q in np.argsort(k) if real[q]][:12]
            for q in w:
                y, x = ndi.center_of_mass(lab == q + 1)
                crops['%s-%d' % ('bright' if sign > 0 else 'dark', q + 1)] = (int(y), int(x), int(best[i][q + 1]), float(k[q]), int((lab == q + 1).sum()))
np.savez('G:/strehl-work/qf-pitfloor/stage/small-%s%s.npz' % (tag, '-next' * ('next' in sys.argv) + '-mirror' * ('mirror' in sys.argv)), x=S.x, y=S.y, **{n: v for n, v in g.items()})
json.dump(crops, open('G:/strehl-work/qf-pitfloor/stage/small-%s%s.json' % (tag, '-next' * ('next' in sys.argv) + '-mirror' * ('mirror' in sys.argv)), 'w'), indent=1)
