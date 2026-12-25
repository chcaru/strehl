"""The bench's own answers at the two pits: w.why and written_by, as filled and under the haze rule, and what the folds hold.
python calls.py plain|rule ..."""
import sys, numpy as np, bench
from bench.render import held
import replay as r
G = r.G; RULE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}; P = {'P1': (4950, 3580), 'P2': (4587, 3810)}
told = {}
w = r.window()
with held('window folds, two recipes, each with and without the clamp', 20):        # one turn in the queue, the folds one after another
    for name in sys.argv[1:]:
        recipe = dict(w.recipe) | (RULE if name == 'rule' else {})
        a = bench.fold(w, recipe, on='processor', filled_by=w.build); told[name] = a, a.written_by
for name in sys.argv[1:]:
    w = r.window(); w._told = told[name]        # why() cannot be given another build or another recipe: its folds are put in from outside
    for p, (x, y) in P.items(): print(name, p, '\n' + str(w.why(x, y)), '\n', flush=True)
    a, by = w._told; x0, y0 = w.where(0, 0)
    np.savez(G / f'out/call-{name}.npz', light=a.light, winner=np.array(a.winner, np.int16), sure=np.array(a.sure, np.float16), by=by)
    for p, (x, y) in P.items():
        for h in (8, 12, 18): print(name, p, 'written by, %d px round it:' % (2 * h), {n: round(float((by[y - y0 - h:y - y0 + h, x - x0 - h:x - x0 + h] == v).mean()), 3) for v, n in enumerate(a.WRITERS)}, flush=True)
    print(name, 'the whole wide window:', {n: round(float((by == v).mean()), 3) for v, n in enumerate(a.WRITERS)})
    mine = np.load(G / f'out/my-{name}.npy'); d = np.abs(mine - a.light); m = np.s_[896:-896, 896:-896]
    print(name, 'the replica against this fold: wide max %.3f p99.9 %.4f, middle max %.3f p99.9 %.4f; plus: fold against the kept whole render, middle max %.3f' % (d.max(), np.quantile(d, .999), d[m].max(), np.quantile(d[m], .999), np.abs(a.light - w.whole)[m].max()), flush=True)
