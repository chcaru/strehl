"""Forms of the join against lines C2 and R, and the black and bright faults of round 1, in numpy.
    python -B forms.py c2 | rim | known"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'reviews/qf-joinblack'))
from mine import *                                                                 # noqa: E402
import faint                                                                       # noqa: E402

guard(6)
LO = BLACK + .75 * FULL
MINE = 'G:/strehl-work/qf-review-joinblack/out/'
ALL = (*[(f, k) for f, k, _ in PLACES], (MINE + 'r1', 126), (MINE + 'r2', 126))


def all_three(P):
    """At each site, all three colours of both exposures: pulls, the four photosites' least and most, each colour's own weight."""
    if hasattr(P, 'L3'):
        return
    L, S = P.exp
    (lx, ly), (sx, sy) = P.at
    e = lambda f: np.stack([np.stack([f(c, p) for p in range(P.shape[0])]) for c in range(3)])
    low, high = (np.maximum(e(lambda c, p: most(L.colour[c], lx[p], ly[p], 0, 1, f)), 0) for f in (np.minimum, np.maximum))
    P.L3 = np.clip(e(lambda c, p: pull(L.put[c], lx[p], ly[p])), low, high)
    P.S3 = P.ratio * np.maximum(e(lambda c, p: pull(S.put[c], sx[p], sy[p])), 0)
    # As the engine has it: only a photosite's own colour keeps less than whole steps of the shorter exposure.
    own = {(dx, dy): c for dx, dy, c in P.sites[:4]}
    P.S3e = np.stack([np.stack([P.S3[c, p] if own[P.sites[p][0], P.sites[p][1]] == c else P.ratio * whole(P.S3[c, p] / P.ratio) for p in range(P.shape[0])]) for c in range(3)])
    P.S3, P.S3e = np.maximum(P.S3, low), np.maximum(P.S3e, low)
    P.W3 = ramp(e(lambda c, p: most(L.own[c], lx[p], ly[p], 0, 1)))
    P.c = np.array([c for _, _, c in P.sites])


def pick(P, a):
    return np.stack([a[c, p] for p, c in enumerate(P.c)])


def scale(P, strength=1., most_=4.):
    """How much brighter the long exposure is here than the shorter one, by the colours that the long one holds; 1 where none is held or the shorter one's noise is as large as its light."""
    all_three(P)
    h = 1 - P.W3
    n, d = (h * P.L3).sum(0), (h * P.S3).sum(0)
    v = (h * h * P.ratio ** 2 * (READ2 + GAIN * P.S3 / P.ratio)).sum(0)
    lam = strength * v
    return np.clip((n * d + lam) / np.maximum(d * d + lam, 1e-9), 1 / most_, most_)


def led(P, strength=1., most_=4.):
    """Each colour by its own clip; what comes from the shorter exposure is scaled by the held colours."""
    m = scale(P, strength, most_)
    w = pick(P, P.W3)
    long = np.clip(P.long, P.low, P.high)
    short = np.maximum(P.short, P.low)
    short = np.where((w < 1) | ((P.window >= PIN) & (P.four_own < PIN)), np.minimum(short, P.high), short * m)
    return np.where(ramp(P.window) > 0, long * (1 - w) + short * w, P.long)


def told_apart(P, z=(2.5, 3.5), rel=(.15, .3)):
    """STREHL_HIGHLIGHT_EDGE=colour. Each colour by its own clip where the two exposures agree; where they do not, by the brightest of the four photosites over all colours.
    `z`: how many of the shorter one's noises they are apart, from where to where; `rel`: how large a part of the light."""
    all_three(P)
    d = np.where(P.W3 < .5, np.abs(P.L3 - P.S3e), 0)
    top = np.maximum(np.maximum(P.L3, P.S3e), 1)
    step = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)
    u = np.minimum(step(d * d / (P.ratio * noise(top / P.ratio)) ** 2, z[0] ** 2, z[1] ** 2), step(d / top, *rel)).max(0)
    mine, all_ = ramp(P.four_own), ramp(P.four)
    w = mine + (all_ - mine) * u
    long = np.clip(P.long, P.low, P.high)
    short = np.maximum(P.short, P.low)
    short = np.where((w < 1) | ((P.window >= PIN) & (P.four_own < PIN)), np.minimum(short, P.high), short)
    return np.where(ramp(P.window) > 0, long * (1 - w) + short * w, P.long)


FORMS = {'today': lambda P: P.today(), 'round 1': lambda P: P.mend(), 'own clip': lambda P: P.mend(own=True), 'colour': told_apart, 'led': led}


def c2():
    all_ = {k: [0, 0] for k in FORMS}
    for f, k in ALL:
        P = Place(f, k)
        at = (ramp(P.window) > 0) & (P.sixteen_own < LO)
        for n, g in FORMS.items():
            v = g(P)
            off = np.abs(v - P.long)[at] > 4 * noise(P.long)[at]
            a, b = P.lineA(v)
            all_[n][0] += off.sum()
            all_[n][1] += at.sum()
            print('%-5s %-22s off by over 4 noises %5d of %5d | round 1 faults under %4d over %4d' % (f[-4:], n, off.sum(), at.sum(), a.sum(), b.sum()), flush=True)
    print('LINE C2:', {n: '%.2f %% within (%d out of %d off)' % (100 - 100 * a / b, a, b) for n, (a, b) in all_.items()})


def rim():
    WB = np.array((.56, 1, .39))
    for lost in ((0, 0), (.4, -.3)):
        for tops in ((1.5, 3), (4, 12)):
            out = {k: [] for k in FORMS}
            for s in range(50):
                r = np.random.default_rng(s)
                P = faint.Made(s, tuple(WB), 15871 * r.uniform(*tops), r.uniform(1, 3), r.uniform(.25, .8), lost=lost, ground=80.)
                t = P.lay(P.true) / WB
                at = P.lay((ramp(P.window) > 0) * 1.).max(2) > 0
                for k, g in FORMS.items():
                    a = P.lay(g(P)) / WB
                    e = ((a[..., (0, 2)] - a[..., (1,)]) - (t[..., (0, 2)] - t[..., (1,)]))[at] / np.maximum(t[at].mean(1, keepdims=True), 300)
                    q = (np.abs(a - t).mean(2) / np.maximum(t.mean(2), 300))[at]
                    out[k].append((np.sqrt((e ** 2).mean()), (abs(e) > .25).mean(), np.sqrt((q ** 2).mean()), a.max() / t.max()))
            print('out of place by %.1f px, top %g to %g times the clip:' % (np.hypot(*lost), *tops))
            for k, v in out.items():
                print('     %-22s rim %.3f of the light, over a quarter at %4.1f %%; off the true light %.3f; top %.2f of the true one' % (k, *(np.mean(v, 0) * (1, 100, 1, 1))), flush=True)


if __name__ == '__main__':
    {'c2': c2, 'rim': rim}[sys.argv[1]]()
    print('peak %.2f GB' % guard.peak)
