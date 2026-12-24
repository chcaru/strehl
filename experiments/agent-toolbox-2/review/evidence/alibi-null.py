"""How much of the doubt map's score is built in, and what does the plainest rival score?   python -B alibi-null.py st0 st1 jav0 jav1

The map scores a block by the best single plane that explains it; the truth it is ranked against is the misfit to ONE of those planes. "sharp plane alone": the same formula with only that plane
allowed, a map that knows nothing but the answer. "bright": the brightest value of today's picture within 6 blocks, no plane read. strict: planes within 3 of the sharp one taken out.
strict formula and constants: ballot.py's, as they stand."""
import pathlib
import sys

import cv2
import numpy as np

src = pathlib.Path('C:/strehl-scratch/impl/wt/tb2-synthesis/experiments/agent-toolbox-2/synthesis/ballot.py').read_text(encoding='utf-8')
exec(src[src.index('def strict'):src.index('def patches')])


def auc(f, b):
    r = np.argsort(np.argsort(f, kind='stable'), kind='stable') + 1.
    n1, n0 = b.sum(), (~b).sum()
    return (r[b].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


for t in sys.argv[1:]:
    L = 'G:/strehl-work/tb2-lab/'
    Z, V = np.load(L + 'arms-%s.npz' % t), np.load(L + 'votes-%s.npz' % t)
    V = {q: V[q] for q in V.files}
    k, use = Z['k'], Z['tex'] & Z['inner']
    h, w = k.shape
    at = np.arange(h)[:, None], np.arange(w)[None]
    m_ = lambda v: v.reshape(h, 16, w, 16).mean((1, 3))  # noqa: E731
    cp = np.sqrt(m_(Z['cb'].astype(np.float64) ** 2))
    bad = (np.sqrt(V['ssd'][0][k, at[0], at[1]]) / np.maximum(cp, 1e-9) > .5) | (np.abs(np.log(np.maximum(V['la'][0], .5) / np.maximum(Z['capm'], .5))) > .1)
    J = np.abs(np.arange(len(V['ev']))[:, None, None] - k)
    M = {'all planes': strict(V, 0, J >= 0), 'sharp plane alone': strict(V, 0, J == 0), 'strict': strict(V, 0, J > 3), 'very strict (over 10 planes off)': strict(V, 0, J > 10),
         'bright within 6 blocks': cv2.dilate(Z['g default'].reshape(h, 16, w, 16).max((1, 3)).astype(np.float32), np.ones((13, 13), np.uint8))}
    print(t, '%d of %d wrong |' % ((bad & use).sum(), use.sum()), ' | '.join('%s %.3f' % (n, auc(m[use], bad[use])) for n, m in M.items()))
