"""Three questions to the panel's files.   python -B alibi.py st0 st1 jav0 jav1

1. The missing juror. `copy` passes every judge that measures closeness to the sharp plane, because it is the sharp plane. But an honest merge averages, so it cannot sit closer to ONE noisy plane than
   that plane's own noise allows. own noise = median over held blocks of (squared misfit to the sharp plane) / (noise of that plane in the detail band). 0 = the plane itself.
2. Does the alibi, which uses no sharp-plane map, find the wrong blocks of the default? AUC against blocks that the sharp plane calls wrong (E > 0.5 or light over 10 % off), with the alibi map moved
   by 10 blocks as placebo, and the plane it names against the sharp plane.
3. What it says at the false green patches of the rule (Sternocera, rectangle 0), as a place among all blocks of the same picture."""
import sys

import numpy as np

import panel as N

S, O = N.S, N.O
for t in sys.argv[1:]:
    Z, V = np.load(O + 'arms-%s.npz' % t), np.load(O + 'votes-%s.npz' % t)
    names = [str(q) for q in V['names']]
    k, tex, inner, capm, cb = Z['k'], Z['tex'], Z['inner'], Z['capm'], Z['cb']
    bh, bw = k.shape
    m_ = lambda v: v.reshape(bh, 16, bw, 16).mean((1, 3))  # noqa: E731
    cp = np.sqrt(m_(cb.astype(np.float64) ** 2))
    at = np.arange(bh)[:, None], np.arange(bw)[None]
    E = {a: np.sqrt(V['ssd'][i][k, at[0], at[1]]) / np.maximum(cp, 1e-9) for i, a in enumerate(names)}
    L = {a: np.log(np.maximum(V['la'][i], .5) / np.maximum(capm, .5)) for i, a in enumerate(names)}
    use = tex & inner
    held = use & (E['default'] < .15)
    nz = V['nv'][k, at[0], at[1]] * .45
    print('\n%s: misfit to the sharp plane over that plane\'s own noise, %d held blocks:' % (t, held.sum()), '  '.join('%s %.2f' % (a, np.median((V['ssd'][i][k, at[0], at[1]] / np.maximum(nz, 1e-6))[held])) for i, a in enumerate(names)))
    for a in ('default', 'rule'):
        al, w = N.alibi(V, names.index(a))
        bad = (E[a] > .5) | (np.abs(L[a]) > .1)
        for nm, D in (('alibi', al), ('moved', np.roll(al, (10, 10), (0, 1)))):
            f, b = D[use], bad[use]
            r = np.argsort(np.argsort(f)) + 1.
            n1, n0 = b.sum(), (~b).sum()
            print('   %-8s %-6s wrong blocks %4d of %4d, AUC %.3f' % (a, nm, n1, n1 + n0, (r[b].sum() - n1 * (n1 + 1) / 2) / max(n1 * n0, 1)), end='')
        print(' | the plane it names is within 3 of the sharp one on %.0f %% of good blocks, %.0f %% of wrong ones' % (100 * (np.abs(w - k) <= 3)[use & ~bad].mean(), 100 * (np.abs(w - k) <= 3)[use & bad].mean()))
    if t == 'st0':
        r0 = S.RECTS['st'][0]
        for X, Y in ((4431, 3248), (5775, 2576), (4239, 3088), (4655, 1776), (6559, 3552)):
            y, x = (Y // 2 - r0[1]) // 16, (X // 2 - r0[0]) // 16
            print('   %d,%d:' % (X, Y), '; '.join('%s alibi %.2f, plane %d, above %.0f %% of all blocks' % (a, al[y, x], w[y, x], 100 * (al[inner] < al[y, x]).mean()) for a, (al, w) in ((a, N.alibi(V, names.index(a))) for a in ('default', 'rule', 'floor4'))), '| light', ' '.join('%s %.0f' % (a, V['la'][names.index(a)][y, x]) for a in ('default', 'rule', 'floor4')))
