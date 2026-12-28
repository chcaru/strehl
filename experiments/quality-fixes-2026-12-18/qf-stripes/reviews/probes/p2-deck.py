"""My blind pages of the chosen scarab: 12 worst places, 12 cells by lot, 4 shams (the grid taken off where none is), 3 plants of 12 %. The same places at half, full and three times. python p2-deck.py"""
from base import *
P = R / 'out/deck'; P.mkdir(exist_ok=True); rng = np.random.default_rng(5150)
c = json.load(open(R / 'out/counts.json'))['chosen']; a = pic(CH); H, W = a.shape[:2]; m = T.Stripes(cells=c['cells'], count=len(c['cells']), size=(W, H)).mask(grow=12); lum = lambda v: (np.asarray(v, np.float32) / 65535) ** 1.1
def far(p, some, d): return all(max(abs(p[0] - q[0]), abs(p[1] - q[1])) > d for q in some)
ok = lambda x, y: 340 < x < W - 340 and 340 < y < H - 340
tell = {}                                                       # a place: the sum of its cells' steps
for g in T._joined(c['cells']): b = max(g, key=lambda q: q['steps']); tell[(b['x'], b['y'])] = sum(q['steps'] for q in g)
worst = []
for p in sorted(tell, key=lambda p: -tell[p]):
    if ok(*p) and far(p, worst, 60): worst.append(p)
    if len(worst) == 12: break
lot = []
for i in rng.permutation(len(c['cells'])):
    p = (c['cells'][i]['x'], c['cells'][i]['y'])
    if ok(*p) and far(p, worst + lot, 60): lot.append(p)
    if len(lot) == 12: break
free = []
while len(free) < 7:
    x, y = int(rng.integers(340, W - 340)), int(rng.integers(340, H - 340)); v = lum(a[y - 20:y + 20, x - 20:x + 20]).max(2)
    if v.min() > .12 and v.mean() > .3 and not m[y - 100:y + 100, x - 100:x + 100].any() and far((x, y), free, 200): free.append((x, y))
todo = [('worst', *p) for p in worst] + [('lot', *p) for p in lot] + [('sham', *p) for p in free[:4]] + [('plant', *p) for p in free[4:]]
key, files, n = {}, 0, 0; row = []
for size, r in (('half', 320), ('full', 160), ('three', 56)):
    tiles = []
    for i in rng.permutation(len(todo)):
        kind, x, y = todo[i]; v = lum(a[y - r:y + r, x - r:x + r]); off = T.without(v); mm = m[y - r:y + r, x - r:x + r, None] > 0
        if kind == 'sham': mm = np.zeros((2 * r, 2 * r, 1), bool); mm[r - 30:r + 30, r - 30:r + 30] = True
        w = np.where(mm, off, v); u = v
        if kind == 'plant': u = v.copy(); s = np.s_[r - 12:r + 12, r - 12:r + 12]; u[s] *= (1 + .12 * T._turned(i % 2, (2 * r, 2 * r))[s])[..., None]
        def show(q):
            q = np.clip(q, 0, 1) ** (1 / 1.1) * 255; q = cv2.resize(q, (r, r), interpolation=cv2.INTER_AREA) if size == 'half' else q.repeat(3, 0).repeat(3, 1) if size == 'three' else q
            return np.uint8(q + .5)
        n += 1; first = bool(rng.integers(2)); two = (show(u), show(w)) if first else (show(w), show(u)); key[n] = dict(size=size, kind=kind, x=x, y=y, grid='A' if first else 'B', cells=int(sum(abs(q['x'] - x) < r and abs(q['y'] - y) < r for q in c['cells'])), strength=max([q['strength'] for q in c['cells'] if abs(q['x'] - x) < 13 and abs(q['y'] - y) < 13] or [0]))
        t = []
        for q, l in zip(two, 'AB'): q = np.pad(q, ((26, 8), (5, 5), (0, 0)), constant_values=40); cv2.putText(q, f'{n}{l}', (8, 19), 0, .6, (255,) * 3, 1, cv2.LINE_AA); t.append(q)
        tiles.append(np.hstack(t))
    for j in range(0, len(tiles), 2): files += 1; cv2.imwrite(str(P / f'page-{files:02d}.png'), np.vstack(tiles[j:j + 2])[..., ::-1])
json.dump(key, open(R / 'out/key.json', 'w')); print(n, 'pairs', files, 'files', cv2.imread(str(P / 'page-01.png')).shape, cv2.imread(str(P / f'page-{files:02d}.png')).shape); print('worst', worst, [round(tell[p]) for p in worst]); print('lot', lot)
