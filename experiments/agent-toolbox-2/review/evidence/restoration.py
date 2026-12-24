"""Does a rule's win before the restoration survive it?   python -B restoration.py

The proposal calls this "not known today" (sections 3.1 and 10, step 3). It can be read from what the haze rule's review left behind: for nine rectangles the replayed fold of the default and of the rule,
scored by block against the sharp plane BEFORE the restoration (guard-*.npz), and for the same blocks the finished masters scored against the raws AFTER it (whole-*.npz). Both use blocks of 32 picture
px on the same grid. The two references are made by different code from different data (the dump; the raws), so a disagreement may be the reference's and not the restoration's: a lower bound.

e: detail error; f: light off. A block has a verdict where the rule changes e by over 0.1, or the size of f by over 0.05. Control: the same with the after-values taken from the block 7 to the right."""
import numpy as np

G = 'G:/strehl-work/qf-review-hazerule/out/'
C = 'C:/strehl-scratch/impl/qf-review-hazerule/out/'
WHOLE = {'dfly': C + 'whole-dfly.npz', 'ggs': C + 'whole-ggs.npz', 'gs': C + 'whole-gs.npz', 'st': G + 'whole-stA.npz'}
T = {}
print('%-6s %6s | %-52s | %-52s | %s' % ('', 'blocks', 'detail: verdicts before, of them same / gone / reversed', 'light: the same', 'mean change of e before, after | control, same detail / light'))
for t in ('dfly0', 'dfly1', 'dfly2', 'ggs0', 'ggs1', 'gs0', 'gs1', 'st0', 'st1'):
    a, w = np.load(G + 'guard-%s.npz' % t), np.load(WHOLE[t[:-1]])
    y, x = a['by'] // 32, a['bx'] // 32
    ok = a['tex'] & a['inner'] & w['tex'][y, x]
    pre = [a['e rule'] - a['e default'], np.abs(a['f rule']) - np.abs(a['f default'])]
    post = [w['e1'][y, x] - w['e0'][y, x], np.abs(w['l1'][y, x]) - np.abs(w['l0'][y, x])]
    xs = np.minimum(x + 7, 296)
    ctl = [w['e1'][y, xs] - w['e0'][y, xs], np.abs(w['l1'][y, xs]) - np.abs(w['l0'][y, xs])]
    s = []
    for p, q, c, lim in zip(pre, post, ctl, (.1, .05)):
        o = []
        for sign in (-1, 1):
            m = ok & (sign * p > lim)
            v = np.array([m.sum(), (m & (sign * q > lim / 2)).sum(), (m & (np.abs(q) <= lim / 2)).sum(), (m & (sign * q < -lim / 2)).sum(), (m & (sign * c > lim / 2)).sum()])
            o.append(v)
        s.append(o)
    T[t] = s
    f = lambda o: 'better %4d: %3d/%3d/%3d  worse %4d: %3d/%3d/%3d' % (*o[0][:4], *o[1][:4])  # noqa: E731
    print('%-6s %6d | %-52s | %-52s | %+.3f %+.3f | %d of %d, %d of %d' % (t, ok.sum(), f(s[0]), f(s[1]), pre[0][ok].mean(), post[0][ok].mean(), s[0][0][4], s[0][0][0], s[1][0][4], s[1][0][0]))
A = np.sum([np.array(s) for s in T.values()], 0)
for n, o in zip(('detail', 'light'), A):
    for k, v in zip(('better', 'worse'), o):
        print('all, %-6s %-6s before: %5d blocks; after: same %5.1f %%, gone %5.1f %%, reversed %5.1f %%; control same %5.1f %%' % (n, k, v[0], *(100 * v[1:] / max(v[0], 1))))

print('\nThe other way round: blocks whose verdict stands in the finished picture. Did the fold show it?')
for i, (n, lim) in enumerate((('detail', .1), ('light', .05))):
    for k, sign in (('better', -1), ('worse', 1)):
        v = np.zeros(4, int)
        for t in ('dfly0', 'dfly1', 'dfly2', 'ggs0', 'ggs1', 'gs0', 'gs1', 'st0', 'st1'):
            a, w = np.load(G + 'guard-%s.npz' % t), np.load(WHOLE[t[:-1]])
            y, x = a['by'] // 32, a['bx'] // 32
            ok = a['tex'] & a['inner'] & w['tex'][y, x]
            p = (a['e rule'] - a['e default'], np.abs(a['f rule']) - np.abs(a['f default']))[i]
            q = (w['e1'] - w['e0'], np.abs(w['l1']) - np.abs(w['l0']))[i][y, x]
            m = ok & (sign * q > lim)
            v += [m.sum(), (m & (sign * p > lim / 2)).sum(), (m & (np.abs(p) <= lim / 2)).sum(), (m & (sign * p < -lim / 2)).sum()]
        print('%-6s %-6s after: %5d blocks; the fold said the same %5.1f %%, nothing %5.1f %%, the reverse %5.1f %%' % (n, k, v[0], *(100 * v[1:] / v[0])))
