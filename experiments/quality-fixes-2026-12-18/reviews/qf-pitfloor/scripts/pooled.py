"""The grid's counts again: only cells where the replay stands for the engine, own reference, both measures.    python -B pooled.py      (after judge.py on the four windows; light)
A cell stands if under 5 % of its px are off by over 5 % of the light. Better, worse: alike by over 0.05 (the lane's count), and kept by over 0.1 (which sees blur; alike does not)."""
import numpy as np
import own
T = {}
for name, tag in (('cy/w0', 'cyA'), ('cy/w1', 'cyB'), ('be/w0', 'beP'), ('beF', 'beF')):
    j = np.load(own.OUT + 'out/judge-%s.npz' % name.replace('/', '-'))
    R, K = j['pair'].shape
    W = own.opened(name)
    e = own.pic(W.fold)
    r = np.load('G:/strehl-work/qf-pitfloor/stage/cells-%s.npz' % tag)['today']
    c = lambda v: v[:R * 48, :K * 48].reshape(R, 48, K, 48).mean((1, 3))      # noqa: E731
    same = c((np.abs(r - e) > .05 * np.maximum(e, 5)).astype(float)) < .05
    ok = (j['r'] >= .5) & (j['light'] > 5) & (j['pair'] > 1) & (j['pair'] < W.n - 3)
    ok[:2], ok[-2:], ok[:, :2], ok[:, -2:] = [False] * 4
    t = j['engine today|fine']
    print('%s: judged %d, the replay stands at %d; lost there %d' % (tag, ok.sum(), (ok & same).sum(), (ok & same & (t[0] < .7)).sum()))
    for s, m in (('all', ok & same), ('lost', ok & same & (t[0] < .7))):
        for a in ('replay least held', 'replay rule cf', 'replay cf, least held', 'replay cf + F5'):
            v = j[a + '|fine']
            q = np.array([(v[1] - t[1] > .05)[m].sum(), (v[1] - t[1] < -.05)[m].sum(), (v[0] - t[0] > .1)[m].sum(), (v[0] - t[0] < -.1)[m].sum()])
            gap = ((v[0] - t[0]) / (1 - t[0]))[m & (t[0] < .7)]
            print('   %-5s %-24s alike %4d better %3d worse | kept %4d better %3d worse%s' % (s, a, *q, ' | share of the missing grain given back, median %.2f' % np.median(gap) if s == 'lost' and len(gap) else ''))
            T.setdefault((s, a), []).append(np.append(q, m.sum()))
print('all four')
for k, v in T.items():
    print('   %-5s %-24s cells %d: alike %d better %d worse | kept %d better %d worse' % (*k, sum(v)[4], *sum(v)[:4]))
