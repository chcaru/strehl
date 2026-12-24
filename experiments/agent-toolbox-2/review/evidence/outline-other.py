"""The draft's outline from seven frames against an outline of the long capture found by ANOTHER rule.   python -B outline-other.py

The director note's 0.99 and 0.94 compare one rule with itself on more frames, so an error of the rule itself (closing, holes filled, the threshold) counts as agreement. Here the long capture is
outlined by three other rules on the same cells: Otsu's limit on the best detail with no closing; the light alone (Otsu on the log of the greatest green); the spread of a cell's detail over the
planes (a cell that is ever in focus varies). None is the truth. What counts is how far they part."""
import pathlib
import sys

import numpy as np
from scipy import ndimage as nd

sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb2-synthesis/experiments/agent-toolbox-2/director')
import verdict as v  # noqa: E402

R = pathlib.Path('G:/strehl-work/tb2-director')


def otsu(a):
    h, e = np.histogram(a, 256)
    c, p = (e[1:] + e[:-1]) / 2, h / h.sum()
    w, m = np.cumsum(p), np.cumsum(p * c)
    with np.errstate(all='ignore'):
        s = (m[-1] * w - m) ** 2 / (w * (1 - w))
    return c[np.nanargmax(s)]


big = lambda m: (lambda L: L == 1 + np.argmax(np.bincount(L.ravel())[1:]))(nd.label(nd.binary_fill_holes(m), np.ones((3, 3)))[0])  # noqa: E731
for name, survey, full in (('second beetle', 'survey', 'passA'), ('first beetle', 'jsurvey', 'jpass1')):
    f, s, c = v.load(R / (full + '.npz'))
    own, _ = v.outline(c[:, 3].max(0))
    d = np.log(np.maximum(c[:, 3], 1e-3))
    top = nd.median_filter(d.max(0), 3)
    g = np.log(np.maximum(nd.uniform_filter(c[:, 1].max(0), 3), .5))
    sp = nd.median_filter(d.max(0) - np.median(d, 0), 3)
    M = {'its own rule': own, 'Otsu on detail': big(top > otsu(top)), 'light alone': big(g > otsu(g)), 'spread over planes': big(sp > otsu(sp))}
    f, s, c = v.load(R / (survey + '.npz'))
    i = v.spread(f, 7)
    m7, _ = v.outline(c[i][:, 3].max(0))
    print(name, '| seven frames cover %.3f |' % m7.mean(), ' | '.join('%s: covers %.3f, agreement %.3f, sides %d' % (n, q.mean(), v.iou(m7, q), len(v.cuts(q))) for n, q in M.items()))
