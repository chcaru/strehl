"""PLANES=mended python sharp13.py : the thirteen's and the list's own planes, measured again on the mended planes (same px, same plane); writes mended/ref/thirteen.json and scarab-glints.json."""
import json, numpy as np, cv2; from common import *; from lineab import area
assert MENDED; w = window('scarab'); X, Y = w.where(0, 0); old = bench.Window(STORE / 'scarab', store=OUT / 'store').wide; P = json.load(open(OUT.parent / 'ref/thirteen.json')); rows = []
for o in P: a, b = (area(np.asarray(z.planes[o['plane']]), o['y'] - Y, o['x'] - X) for z in (old, w)); rows.append((o['sharp'], a, b)); o['sharp'] = b
print('thirteen, area of the sharp plane: kept window', [r[1] for r in rows], '| mended', [r[2] for r in rows]); json.dump(P, open(OUT / 'ref/thirteen.json', 'w'))
G = json.load(open(OUT.parent / 'ref/scarab-glints.json')); r = []
for q in sorted({p['plane'] for p in G}):
    v = np.asarray(w.planes[q]); m = cv2.blur(np.ascontiguousarray(v[..., 1]).astype(np.float32), (3, 3))
    for p in G:
        if p['plane'] == q: a = area(v, p['i'], p['j']); t = float(m[p['i'] - 5:p['i'] + 6, p['j'] - 5:p['j'] + 6].max()); r.append((a / p['area'], t / p['top'])); p['area'] = a; p['top'] = t
print('list of %d: mended sharp area over the kept one\'s, 10 50 90 %%: %s; top %s' % (len(G), np.round(np.quantile([x[0] for x in r], (.1, .5, .9)), 2), np.round(np.quantile([x[1] for x in r], (.1, .5, .9)), 2))); json.dump(G, open(OUT / 'ref/scarab-glints.json', 'w'))
