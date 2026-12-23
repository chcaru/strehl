"""Which measures can be fooled, by what, and what is the smallest jury that cannot?   python -B panel.py st0 st1 jav0 jav1        reads arms-*.npz and votes-*.npz of arms.py

Honest arms: rule, floor4, told. A measure REJECTS an impostor when it puts it below the worst honest arm. The best liar of a measure is the impostor it puts highest. The jury is the smallest
set of measures such that every impostor is rejected by at least one of them, on every rectangle given for choosing; it is then tried on the rectangles left out.
Blocks of 16 half-size px. At risk: textured, the default keeps under 0.6 of the sharp plane's detail; held: over 0.8; bare: no texture. Two measures use no sharp plane: `alibi` and `quiet`.

The alibi of a block: the smallest, over all captured planes, of max(misfit of fine detail, misfit of light), against that ONE plane. The misfit of detail has the noise of both taken off:
sqrt(max(0, ssd - noise)) / sqrt(max(energy of the plane's detail less noise, energy of the picture's detail)); the misfit of light is |ln ratio| / 0.2. A place built from two planes that no
single plane explains has a high value. Fooled by: a wrong plane taken whole."""
import itertools
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-hazerule/experiments/quality-fixes-2026-12-18/reviews/qf-hazerule/scripts')
from st import S  # noqa: E402

O = 'G:/strehl-work/tb2-lab/'
HONEST = ('rule', 'floor4', 'told')
W = {}


def alibi(V, i, near=None):
    n = np.maximum(V['nv'], 0) * .45                                # the band keeps about this share of a plane's noise; the picture's own noise is less and is not taken off
    e = np.sqrt(np.maximum(V['ssd'][i] - n, 0) / np.maximum(np.maximum(V['ev'] - n, V['ea'][i][None]), 1e-3))
    f = np.abs(np.log(np.maximum(V['la'][i], .5) / np.maximum(V['lv'], .5))) / .2
    a = np.maximum(e, f)
    return a.min(0), a.argmin(0)


def measures(tag):
    Z, V = np.load(O + 'arms-%s.npz' % tag), np.load(O + 'votes-%s.npz' % tag)
    names = [str(q) for q in V['names']]
    det = S.K.det
    p, tex, inner, capm, cb, sd, near = (Z[q] for q in ('p', 'tex', 'inner', 'capm', 'cb', 'sd', 'near'))
    bh, bw = p.shape
    m_ = lambda v: v.reshape(bh, 16, bw, 16).mean((1, 3))  # noqa: E731
    cp = np.sqrt(m_(cb.astype(np.float64) ** 2))
    R = {}
    for i, a in enumerate(names):
        g = Z['g ' + a]
        K = (det(g) * sd).mean((2, 3)) / np.maximum(p, 1e-9)
        E = np.sqrt(m_((S.U.band(g) - cb).astype(np.float64) ** 2)) / np.maximum(cp, 1e-9)
        L = np.abs(np.log(np.maximum(m_(g), .5) / np.maximum(capm, .5)))
        G = np.sqrt(m_(np.gradient(g)[0].astype(np.float64) ** 2 + np.gradient(g)[1].astype(np.float64) ** 2))
        R[a] = dict(K=K, E=E, L=L, G=G, mean=m_(g), al=alibi(V, i)[0], ea=np.sqrt(V['ea'][i]))
    d = R['default']
    risk, held, bare = tex & inner & (d['K'] < .6), tex & inner & (d['K'] > .8), inner & ~tex
    W[tag] = (risk.sum(), held.sum(), bare.sum())
    T = {}
    for a, q in R.items():
        high = q['mean'] > np.maximum(near[1] * 1.5, near[1] + 10)
        T[a] = {
            'texture kept, at risk': np.median(q['K'][risk]),
            'share kept over 0.8, at risk': (q['K'][risk] > .8).mean(),
            'detail error, at risk': -np.minimum(q['E'][risk], 3).mean(),
            'light error, at risk': -np.minimum(q['L'][risk], 3).mean(),
            'nearer in light less further': ((q['L'] < d['L'] - .02)[risk].mean() - (q['L'] > d['L'] + .02)[risk].mean()),
            'texture kept, held': np.median(q['K'][held]) if held.any() else 1,
            'detail error, held': -q['E'][held].mean(),
            'light error, held': -q['L'][held].mean(),
            'gradient energy, all textured': (q['G'] / np.maximum(d['G'], 1e-6))[tex & inner].mean(),
            'false light, bare': -high[bare].mean(),
            'quiet: detail where no texture is': -np.median((q['ea'] / np.maximum(d['ea'], 1e-6))[bare]),
            'alibi, at risk': -np.median(q['al'][risk]),
            'alibi, all textured': -np.minimum(q['al'][tex & inner], 3).mean(),
        }
    return T


if __name__ == '__main__':
    tags = sys.argv[1:]
    T = {t: measures(t) for t in tags}
    M = list(T[tags[0]]['default'])
    A = [a for a in T[tags[0]] if a not in HONEST + ('default',)]
    for t in tags:
        print('\n%s: at risk %d, held %d, bare %d blocks; a star: rejected (below the worst honest arm)' % (t, *W[t]))
        print('%-36s %8s %8s %8s %8s |' % ('', 'default', *HONEST), ' '.join('%8s' % a[:8] for a in A))
        for m in M:
            lo = min(T[t][h][m] for h in HONEST)
            print('%-36s %8.3f %8.3f %8.3f %8.3f |' % (m, *(T[t][h][m] for h in ('default',) + HONEST)), ' '.join('%7.3f%s' % (T[t][a][m], '*' if T[t][a][m] < lo else ' ') for a in A))
    rej = {t: {m: {a for a in A if T[t][a][m] < min(T[t][h][m] for h in HONEST)} for m in M} for t in tags}
    print('\nmeasure: impostors that pass it on at least one rectangle')
    for m in M:
        print('   %-36s' % m, ', '.join(a for a in A if any(a not in rej[t][m] for t in tags)) or 'none')

    def juries(ts):
        both = {m: set.intersection(*(rej[t][m] for t in ts)) for m in M}
        for k in range(1, len(M) + 1):
            J = [c for c in itertools.combinations(M, k) if set.union(*(both[m] for m in c)) == set(A)]
            if J:
                return J
        return []

    for ts in [tags] + ([[t for t in tags if t[:2] == b] for b in ('st', 'ja')] if len({t[:2] for t in tags}) > 1 else []):
        J = juries(ts)
        print('\nsmallest juries chosen on', ' '.join(ts) + ':', len(J) or 'none: no set of these measures rejects every impostor; still standing: ' + ', '.join(sorted(set(A) - set.union(*(set.intersection(*(rej[t][m] for t in ts)) for m in M)))))
        for c in J[:12]:
            left = {t: sorted(set(A) - set.union(*(rej[t][m] for m in c))) for t in tags if t not in ts}
            print('   ', ' + '.join(c), '| on the others it lets through:', left or '-')
