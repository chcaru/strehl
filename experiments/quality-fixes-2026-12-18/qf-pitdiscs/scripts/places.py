"""The twelve places of the blind sheet and the three far from any pit, fixed before a cured picture was seen: two pits, four others by eye on the small baseline, the rest by lot."""
import json, numpy as np, replay as r
g = np.load(r.G / 'out/my-rule.npy')[..., 1]; rng = np.random.default_rng(1224); X, Y = 3072, 2560
named = {'P1': (4950, 3570), 'P2': (4590, 3805), 'pit 3': (3692, 3108), 'pit 4': (3960, 3608), 'pit 5': (4904, 3240), 'pit 6': (5276, 3958)}
far = lambda i, j: all(np.hypot(X + j - x, Y + i - y) > 90 for x, y in named.values())
t = [(i, j) for i in range(496, 2096, 48) for j in range(496, 2096, 48) if far(i, j)]; part = lambda i, j: g[i - 24:i + 24, j - 24:j + 24]
skin = [q for q in t if 20 < np.median(part(*q)) < 400 and np.percentile(part(*q), 99) < 1500]; glint = [q for q in t if np.percentile(part(*q), 99) > 4000]
for n, pool in (('skin', skin), ('glint', glint)):
    for k, q in enumerate(rng.choice(len(pool), 3, replace=False)): named['%s %d' % (n, k + 1)] = (X + pool[q][1], Y + pool[q][0])
json.dump({k: [int(a) for a in v] for k, v in named.items()}, open(r.G / 'out/places.json', 'w'), indent=1); print(named, len(skin), len(glint))
