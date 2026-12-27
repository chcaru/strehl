"""What a merge could give that has both mends: each cell from the better of two arms (the nearer to 1). An estimate from above, no picture:
python -B better.py <window> <arm> <arm>       after score.py and skin.py with both"""
from common import *
name, p, q = sys.argv[1:]
t = np.load(G / 'out' / f'groups-{name}.npz'); s = np.load(G / 'out' / f'scores-{name}.npz'); k = np.load(G / 'out' / f'skin-scores-{name}.npz')
for n, d, use in (('all', s, t['all']), ('without glints', k, k['use'])):
    print(n, int(use.sum()), 'cells')
    for z in SIZES:
        a, b = d[f'{p}|{z}'][use], d[f'{q}|{z}'][use]; best = np.where(np.abs(np.log(np.maximum(a, .01))) < np.abs(np.log(np.maximum(b, .01))), a, b)
        print(f'   {z:<8}' + ''.join(f'  {m}: middle {np.median(v):.2f}, lowest tenth {np.quantile(v, .1):.2f}, under 0.7 in {np.mean(v < .7):.1%}' for m, v in ((p, a), (q, b), ('the better', best))))
