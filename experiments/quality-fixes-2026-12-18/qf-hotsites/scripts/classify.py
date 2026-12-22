"""qf-hotsites: a random sample of the places changed on the animal, each with its cause and, on a path, its witnesses.

    python classify.py <changed npz> <off master> <on master> <truth npz> <warp map> <cover> <seed> <n per stratum> <out json>

Strata by the place's largest change in the exported file, in PQ code values of 1023: 3 to 5, 6 to 10, over 10. Per place,
over a 7 x 7 window: the largest relative change of the LINEAR masters (0 = the stack is the same there and the export
alone moved), and the nearest path (site, plane). For a place within 4 px of a path, the raw witnesses of truth.py for that
site in that plane, the mean of its shots with a reading: own excess over the ring, what the repair left, and what other
sites that saw the spot say (twin: same group; next: planes before and after), all over the same ring."""
import json
import sys

import numpy as np
import tifffile

sys.dont_write_bytecode = True
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import paths

z, T = np.load(sys.argv[1]), np.load(sys.argv[4])
A, B = (tifffile.imread(f) for f in sys.argv[2:4])
scale = np.iinfo(A.dtype).max if A.dtype.kind == 'u' else 1.0
P = paths.placements(sys.argv[5])
cover, seed, n = float(sys.argv[6]), int(sys.argv[7]), int(sys.argv[8])
X, Y = paths.forward(T['x'], T['y'], P, cover)                                    # planes, sites
animal = z['around'] >= .02
rng = np.random.default_rng(seed)
R = 3
rows, pop = [], {}
for name, lo, hi in (('3 to 5', 3, 5), ('6 to 10', 6, 10), ('over 10', 11, 1e9)):
    k = np.nonzero(animal & (z['codes'] >= lo) & (z['codes'] <= hi))[0]
    pop[name] = len(k)
    for i in rng.choice(k, min(n, len(k)), replace=False):
        x, y = float(z['x'][i]), float(z['y'][i])
        u, v = int(round(x)), int(round(y))
        a, b = (M[max(v - R, 0):v + R + 1, max(u - R, 0):u + R + 1, :3].astype(np.float64) / scale for M in (A, B))
        r = float((np.abs(a - b).max(-1) / (np.maximum(np.abs(a), np.abs(b)).max(-1) + 1e-4)).max())
        d = np.hypot(X - x, Y - y)
        p, s = np.unravel_index(d.argmin(), d.shape)
        e = dict(stratum=name, x=u, y=v, codes=int(z['codes'][i]), px=int(z['px'][i]), nits=round(float(z['nits'][i]), 3),
                 around=round(float(z['around'][i]), 2), master=round(r, 5), path=round(float(d[p, s]), 1))
        if d[p, s] <= 4:
            m = T['med'][s, p]
            q = lambda k: (None if np.isnan(w := T[k][s, p] - m).all() else round(float(np.nanmean(w)), 1))     # noqa: E731
            e.update(site=[int(T['x'][s]), int(T['y'][s])], plane=int(p), ring=round(float(np.mean(m)), 1), own=q('v'), left=q('new'),
                     twin=q('twin'), before=q('before'), after=q('after'))
        rows.append(e)
json.dump(dict(seed=seed, population=pop, rows=rows), open(sys.argv[9], 'w', newline='\n'), indent=0)
for name in pop:
    q = [e for e in rows if e['stratum'] == name]
    near = [e for e in q if e['path'] <= 4]
    print('%s codes: %d places, %d drawn; on a path %d; off a path with the master changed by over 0.1 %%: %d, over 1 %%: %d; master untouched: %d'
          % (name, pop[name], len(q), len(near), sum(e['path'] > 4 and e['master'] > .001 for e in q),
             sum(e['path'] > 4 and e['master'] > .01 for e in q), sum(e['master'] == 0 for e in q)))
for e in rows:
    if e['path'] <= 4 or e['codes'] > 10:
        print(e)
