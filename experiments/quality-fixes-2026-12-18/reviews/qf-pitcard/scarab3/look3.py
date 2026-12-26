"""Rules 2, 3 and 4 by eye: shot, C, K2, K3 at the owner's settings, two brightnesses.   python -B look3.py"""
from pics import *
L = json.loads((O / 'look.json').read_text()); FIVE = [(3162, 3633), (3560, 5666), (3786, 2437), (2658, 3344), (3512, 3254)]; MORE = [(5864, 4134), (2254, 4274), (1913, 7940), (1969, 3017), (3741, 2198)]
P = [(p, 'the five') for p in FIVE] + [(p, 'new hole or light') for p in MORE] + [((r['x'], r['y']), k) for k, v in L.items() for r in v]; done, K = set(), []
for p, k in P: p not in done and K.append((p, k)); done.add(p)
have = [p for p, _ in K if within(*p, HALF + PAD)]; near = {(r['x'], r['y']): (r['window'], r['near']) for v in L.values() for r in v if r.get('window')}; rest = sharpest([p for p in have if p not in near]); sh = {p: tuple(near.get(p) or rest[p]) for p in have}; wh = lay('lookshot', sh); cells = []
for (x, y), k in K:
    x_, y_ = min(max(x, HALF), 6336 - HALF), min(max(y, HALF), 9504 - HALF); rows = [np.hstack([np.pad(v.repeat(3, 0).repeat(3, 1), ((0, 4), (0, 4), (0, 0))) for v in [cut(wh[x, y], t, x, y) if (x, y) in wh else np.full((90, 90, 3), 60, 'u1')] + [cut(a, t, x_, y_) for a in ARMS]]) for t in 'nb']; im = np.vstack(rows); hd = np.zeros((22, im.shape[1], 3), 'u1'); cv2.putText(hd, '%d,%d %s | %s | C | K2 | K3' % (x, y, k, 'shot %d' % sh[x, y][1] if (x, y) in sh else 'no shot'), (6, 16), 0, .5, (255, 255, 0), 1, 16); cells.append(np.pad(np.vstack([hd, im]), ((0, 8), (0, 8), (0, 0)), constant_values=90))
for i in range(0, len(cells), 3): cv2.imwrite(str(O / ('look-%02d.png' % (i // 3 + 1))), np.vstack(cells[i:i + 3])[..., ::-1])
print(len(cells), 'places'); [print(i // 3 + 1, *p, k) for i, (p, k) in enumerate(K)]
