"""Can the alibi be asked of the kept planes only, so that the undecided master answers it and no stack has to be read again?   python -B alibi-from-front.py <folder of tb2-lab> st0 st1 jav0 jav1

The lab note's alibi of a block tries EVERY captured plane. The undecided master holds only the planes that no other beats by three times the evidence at no less contrast. Here the same test (ratio 3)
drops planes block by block (16 half-size px, energy of the detail band less its noise as evidence, that over light as contrast), and the alibi may use only what is left.
It is a stand-in: the file would hold this by level and place, not by block.

Written before the first run. It stands if the score against the sharp plane (the chance that a wrong block is doubted more than a right one) falls by no more than 0.01 on any rectangle. `strict`: the
sharp plane and three neighbours to each side taken away first, so that nothing is built in. Also asked: does a WRONG PLANE TAKEN WHOLE (the panel's plane+20), which has a perfect alibi among all
planes, lose it here? Median alibi of each arm: low = explained."""
import sys

import numpy as np

O = sys.argv[1].rstrip('/') + '/'


def auc(f, b):
    r = np.argsort(np.argsort(f, kind='stable'), kind='stable') + 1.
    n1, n0 = b.sum(), (~b).sum()
    return (r[b].sum() - n1 * (n1 + 1) / 2) / max(n1 * n0, 1)


for t in sys.argv[2:]:
    Z, V = np.load(O + 'arms-%s.npz' % t), np.load(O + 'votes-%s.npz' % t)
    V = {q: V[q] for q in V.files}
    names = [str(q) for q in V['names']]
    k, use = Z['k'], Z['tex'] & Z['inner']
    h, w = k.shape
    at = np.arange(h)[:, None], np.arange(w)[None]
    noise = np.maximum(V['nv'], 0) * .45
    e = np.maximum(V['ev'] - noise, 0)
    c = np.sqrt(e) / np.maximum(V['lv'], 1)
    kept = np.stack([~((e >= 3 * e[j]) & (c >= c[j])).any(0) & (e[j] > 0) for j in range(len(e))])
    far = np.abs(np.arange(len(e))[:, None, None] - k) > 3

    def alibi(i, on):
        d = np.sqrt(np.maximum(V['ssd'][i] - noise, 0) / np.maximum(np.maximum(V['ev'] - noise, V['ea'][i][None]), 1e-3))
        f = np.abs(np.log(np.maximum(V['la'][i], .5) / np.maximum(V['lv'], .5))) / .2
        return np.minimum(np.where(on, np.maximum(d, f), 9).min(0), 9)

    cp = np.sqrt((Z['cb'].astype(np.float64) ** 2).reshape(h, 16, w, 16).mean((1, 3)))
    i = names.index('default')
    bad = (np.sqrt(V['ssd'][i][k, at[0], at[1]]) / np.maximum(cp, 1e-9) > .5) | (np.abs(np.log(np.maximum(V['la'][i], .5) / np.maximum(Z['capm'], .5))) > .1)
    print('%s: %d textured blocks, %d wrong today; planes kept a block: mean %.1f of %d, 99 %% %d; the sharp plane is among them at %.1f %%' % (
        t, use.sum(), (bad & use).sum(), kept.sum(0)[use].mean(), len(e), np.percentile(kept.sum(0)[use], 99), 100 * kept[k, at[0], at[1]][use].mean()))
    for n, on in (('all planes', np.ones_like(far)), ('kept planes', kept), ('all, strict', far), ('kept, strict', kept & far)):
        print('   %-12s score %.3f | median alibi: ' % (n, auc(alibi(i, on)[use], bad[use])) + '  '.join('%s %.2f' % (a, np.median(alibi(names.index(a), on)[use])) for a in ('default', 'rule', 'told', 'plane+20', 'copy', 'blur', 'deep10')))
