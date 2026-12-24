"""What separates a plane that is sharp at a place from one that is not, and does the border move with the level, the light or the subject?

    python -B planes.py <tag><rect> ...        in the review's replay (its dumps, st.py; read only), before the restoration; about 5 GB: under the lock

Every cell of levels 2 to 4 in a textured block whose sharp plane the raws name, where the greatest evidence is over the rule's ramp. Contrast is what the floor
looks at: the finest level's detail over the plane's own light at that level, noise taken off.
  right   the greatest contrast of the planes within 3 of the block's sharp plane
  wrong   of the planes more than 12 away from it, the contrast of the one with the most weight under the rule, where that weight is over the weight of all near planes together
`err` is the lowest sum of the two shares on the wrong side of one border, and the border that gives it. A border that differs by level or light says what a number should follow."""
import sys

import numpy as np
import torch

sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-hazerule/experiments/quality-fixes-2026-12-18/reviews/qf-hazerule/scripts')
import st as T  # noqa: E402
from stageb import Q, U  # noqa: E402

G = 'G:/strehl-work/qf-review-hazerule/out/guardf-%s.npz'
B = np.geomspace(.005, 1, 60)


def line(name, right, wrong):
    if len(right) < 30 or len(wrong) < 30:
        print('   %-34s right %6d, wrong %5d' % (name, len(right), len(wrong)))
        return
    e = [(right < b).mean() + (wrong > b).mean() for b in B]
    k = int(np.argmin(e))
    q = lambda v: ' '.join('%.3f' % x for x in np.percentile(v, (5, 25, 50, 75, 95)))  # noqa: E731
    print('   %-34s right %6d: %s; under 4 %%: %.1f %%, under 8 %%: %.1f %% | wrong %5d: %s; under 4 %%: %.0f %%, under 8 %%: %.0f %% | border %.3f, err %.2f (at 0.04: %.2f, 0.06: %.2f)' % (
        name, len(right), q(right), 100 * (right < .04).mean(), 100 * (right < .08).mean(), len(wrong), q(wrong), 100 * (wrong < .04).mean(), 100 * (wrong < .08).mean(), B[k], e[k],
        *((right < b).mean() + (wrong > b).mean() for b in (.04, .06))))


for a in sys.argv[1:]:
    tag, r = a[:-1], int(a[-1])
    P, g = T.load(tag, r), np.load(G % a)
    light = T.light(P)
    con, ab = T.contrast(P, tag, r)
    n = len(P['W2'])
    print('%s: planes %d, noise line %.3f light + %.1f' % (a, n, *ab))
    R, W, LR, LW = [], [], [], []
    for q in (2, 3, 4):
        e, w = P['e0_%d' % q], P['W%d' % q].double() * U.factor(P, q, **U.III)
        s = 2 ** (4 - q)
        kb, tex = (torch.from_numpy(np.kron(g[v].astype(np.int64), np.ones((s, s), np.int64))) for v in ("kb", "tex"))
        h, v = kb.shape[0], kb.shape[1]
        h, v = min(h, e.shape[1]), min(v, e.shape[2])
        kb, tex, e, w, c, li = kb[:h, :v], tex[:h, :v] > 0, e[:, :h, :v], w[:, :h, :v], con[q][:, :h, :v], light[q][:, :h, :v]
        off = (torch.arange(n).view(-1, 1, 1) - kb[None]).abs()
        on = tex & (e.amax(0) > 1.4 * Q.GATE)
        near = torch.where(off <= 3, c, torch.full((), -1.))
        cr, jr = near.max(0)
        far = torch.where(off > 12, w, torch.zeros(()).double())
        wf, jw = far.max(0)
        won = on & (wf > torch.where(off <= 12, w, torch.zeros(()).double()).sum(0))
        pick = lambda t, j, m: t.gather(0, j[None])[0][m].numpy()  # noqa: E731
        R.append(cr[on].numpy()), W.append(pick(c, jw, won)), LR.append(pick(li, jr, on)), LW.append(pick(li, jw, won))
        line('level %d' % q, R[-1], W[-1])
    x, y, lx, ly = map(np.concatenate, (R, W, LR, LW))
    for lo, hi in ((0, 60), (60, 250), (250, 1000), (1000, 1e9)):
        line('light %g to %g DN' % (lo, hi), x[(lx >= lo) & (lx < hi)], y[(ly >= lo) & (ly < hi)])
    line('all', x, y)
