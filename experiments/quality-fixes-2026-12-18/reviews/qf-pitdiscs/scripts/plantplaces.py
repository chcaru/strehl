import json, numpy as np, replay as r, blocks as b
from scipy import ndimage as nd
z = np.load(r.G / 'out/blocks.npz'); ok = b.usable(z) & (np.abs(z['s1'] - z['s2']) <= 5); s, a = b.judge(np.load(r.G / 'out/my-rule.npy')); good = ok & (s > .75) & (s < 1.3) & (a > .85) & (z['light'] < 300) & (z['light'] > 40) & (z['clamp'] < .5)
q = nd.uniform_filter(good.astype(float), 3) > .6; q &= good; C = np.argwhere(q); rng = np.random.default_rng(20261225); rng.shuffle(C); P = []
print('candidates', len(C))
def free(p, d): return all(np.hypot(*(np.array(p) - x['floor'])) > max(d, x['room']) for x in P)
for i, j in C:                       # ten floors for a glint beside or for haze, by lot
    p = [int(i) * 24 + 12, int(j) * 24 + 12]; n = sum(x['kind'] in ('rim', 'haze') for x in P)
    if n < 10 and free(p, 330): t = rng.uniform(0, 2 * np.pi); P.append(dict(kind='rim' if n % 2 == 0 else 'haze', floor=p, glint=[int(p[0] + 40 * np.sin(t)), int(p[1] + 40 * np.cos(t))], plane=int(z['s2'][i, j]), room=330))
for i, j in C:                       # hairs over a textured floor: 3 and 6 px wide, 6, 12, 25 planes nearer, bright; and three dark ones
    p = [int(i) * 24 + 12, int(j) * 24 + 12]; n = sum(x['kind'] == 'hair' for x in P)
    if n < 9 and free(p, 170): P.append(dict(kind='hair', floor=p, plane=int(z['s2'][i, j]), room=170, angle=float(rng.uniform(0, np.pi)), wide=[3, 6][n % 2], nearer=[6, 12, 25][n % 3], light=float(z['light'][i, j] * (4 if n < 6 else .15))))
json.dump(P, open(r.G / '../plant.json', 'w')); [print(x) for x in P]
