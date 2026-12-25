"""B1: does the cause alone say where the flat blocks are?"""
import numpy as np, replay as r, blocks as b
z = np.load(r.G / 'out/blocks.npz'); ok = b.usable(z); st, al = b.judge(np.load(r.G / 'out/my-rule.npy')); agree = np.abs(z['s1'] - z['s2']) <= 5
print('usable blocks', ok.sum(), 'the two picks of the sharp plane agree within 5 at %.2f' % agree[ok].mean())
def auc(x, y): o = np.argsort(np.argsort(x)); p = y.sum(); return (o[y].sum() - p * (p - 1) / 2) / max(p * (~y).sum(), 1)
for name, m in (('agreed', ok & agree), ('all', ok)):
    bad = (st < .5) | (al < .5); flat = bad & (z['clamp'] > .5); g = z['G']; f, G = flat[m], g[m]
    print('%s: %d blocks, bad %d, flat (bad and clamped over half) %d' % (name, m.sum(), bad[m].sum(), f.sum())); print('   flat blocks with G >= 2: %.2f, >= 3: %.2f | of the others: %.2f, %.2f' % ((G[f] >= 2).mean(), (G[f] >= 3).mean(), (G[~f] >= 2).mean(), (G[~f] >= 3).mean()))
    print('   flat share at G < 1.5: %.4f (%d blocks), 1.5 to 3: %.4f (%d), over 3: %.4f (%d) | ROC area %.2f, shuffled %.2f' % (f[G < 1.5].mean(), (G < 1.5).sum(), f[(G >= 1.5) & (G < 3)].mean(), ((G >= 1.5) & (G < 3)).sum(), f[G >= 3].mean(), (G >= 3).sum(), auc(G, f), auc(np.random.default_rng(1).permutation(G), f)))
    off = np.abs(z['winners'] - z['s2'])[:, m]; print('   share of blocks whose winner is over 8 planes from the sharp one, by size: flat', np.round((off[:, f] > 8).mean(1), 2), 'others', np.round((off[:, ~f] > 8).mean(1), 2))
np.savez(r.G / 'out/cause.npz', flat=flat & ok, bad=bad & ok, ok=ok, agree=agree)
