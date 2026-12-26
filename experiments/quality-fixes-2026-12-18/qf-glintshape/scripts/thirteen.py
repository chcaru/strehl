"""The thirteen glints of line A: the three named ones, and ten by lot. From the planes and today's kept picture (the pit lane's reference array); no merge is made here.
By lot from the scarab's glints that stand alone (no other glint's top within 24 px) and show the fault today: over 2.5 times the sharp plane's area. -> ref/thirteen.json"""
import json, numpy as np
from common import OUT, REF
G = json.load(open(OUT / 'ref/scarab-glints.json')); T = np.load(REF / 'scarab-today.npy', mmap_mode='r'); X, Y = 3584, 3916
def area(v, i, j): c = np.asarray(v[i - 16:i + 16, j - 16:j + 16, 1]); return int((c > np.percentile(c, 99) / 3).sum())
P = np.array([(g['i'], g['j']) for g in G]); A = np.array([area(T, g['i'], g['j']) for g in G]); S = np.array([g['area'] for g in G]); alone = np.array([np.sort(np.hypot(*(P - p).T))[1] > 24 for p in P]); r = A / S
print('all %d glints: today over the sharp plane, quantiles 10 50 90 %%: %s; over 1.5: %.2f, over 2.5: %.2f; alone %d' % (len(G), np.quantile(r, (.1, .5, .9)).round(2), (r > 1.5).mean(), (r > 2.5).mean(), alone.sum()))
named = [(3960, 4561, 142), (4137, 4517, 140), (3889, 5698, 142)]; far = lambda p: all(np.hypot(p[1] + X - x, p[0] + Y - y) > 40 for x, y, _ in named)
C = [k for k in range(len(G)) if alone[k] and r[k] > 2.5 and far(P[k])]; pick = np.random.default_rng(20261225).permutation(len(C))[:10]; out = [dict(x=x, y=y, plane=q, named=True) for x, y, q in named] + [dict(x=G[C[k]]['x'], y=G[C[k]]['y'], plane=G[C[k]]['plane'], named=False) for k in pick]
for o in out: o['today'] = area(T, o['y'] - Y, o['x'] - X)
import bench; from common import window; w = window('scarab')
for o in out: o['sharp'] = area(w.planes[o['plane']], o['y'] - Y, o['x'] - X)
json.dump(out, open(OUT / 'ref/thirteen.json', 'w'), indent=1); print(len(C), 'to draw from'); [print(o, round(o['today'] / o['sharp'], 2)) for o in out]
