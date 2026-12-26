"""Rule 5.   python -B blind3.py make | tell answers.json"""
from pics import *
ZOOM = 3
if sys.argv[1] == 'make':
    r = np.random.default_rng(1227); got = []; A = json.loads((O / 'all-places.json').read_text())
    ok = lambda x, y: within(x, y, 60) and fresh(x, y) and all(max(abs(x - q[0]), abs(y - q[1])) >= 116 for q in got)
    def take(pool, k, kind, pair):
        m = 0
        for x, y in pool:
            if m < k and ok(x, y): got.append((x, y, kind, pair)); m += 1
        print(pair, kind, len(pool), 'to draw from, drew', m)
    B = sorted(A, key=lambda p: -abs(p['gain'])); xy = [(p['x'], p['y']) for p in B]; take(xy, 8, 'largest', ('K2', 'K3')); take([xy[i] for i in r.permutation(len(xy))], 20, 'lot', ('K2', 'K3'))
    d = np.zeros((9504, 6336), 'u1')
    for t in 'nb': a, b = seen('C', t), seen('K3', t); [d.__setitem__(np.s_[y:y + 512], np.maximum(d[y:y + 512], (np.abs(np.asarray(a[y:y + 512], 'i4') - b[y:y + 512]).max(-1) // 257).astype('u1'))) for y in range(0, 9504, 512)]
    m = d >= 20; c, lab, st, ce = cv2.connectedComponentsWithStats(m.astype('u1')); s = np.bincount(lab.ravel(), d.ravel(), c); j = [i for i in range(1, c) if st[i, 4] >= 25 and within(int(ce[i][0]), int(ce[i][1]), 60)]; print('places that differ as shown, C and K3, in the windows', len(j)); j.sort(key=lambda i: -s[i]); xy = [(int(ce[i][0]), int(ce[i][1])) for i in j]
    take(xy, 8, 'largest', ('C', 'K3')); take([xy[i] for i in r.permutation(len(xy))], 12, 'lot', ('C', 'K3')); del d, m, lab
    g = cv2.blur(green('C'), (24, 24)); lit = []
    while len(lit) < 400: x, y = int(r.integers(60, 6276)), int(r.integers(60, 9444)); g[y, x] > 60 and within(x, y, 60) and lit.append((x, y))
    take(lit, 8, 'anywhere lit', ('C', 'K3')); del g
    sh = sharpest([q[:2] for q in got]); wh = lay('blindshot', sh); order = [(*q, int(r.integers(2))) for q in got]; i = r.permutation(len(got))
    order += [(*got[q][:2], 'again', got[q][3], 1 - order[q][4]) for q in i[:4]] + [(*got[q][:2], 'same', ('K3', 'K3'), 0) for q in i[4:6]]; key, cells = [], []
    for n, (x, y, kind, pair, f) in enumerate(order, 1):
        two = pair[::-1] if f else pair; rows = [np.hstack([np.pad(v.repeat(ZOOM, 0).repeat(ZOOM, 1), ((0, 4), (0, 4), (0, 0))) for v in (cut(wh[x, y], t, x, y), cut(two[0], t, x, y), cut(two[1], t, x, y))]) for t in 'nb']
        im = np.vstack(rows); hd = np.zeros((22, im.shape[1], 3), 'u1'); [cv2.putText(hd, s, (6 + 274 * q, 16), 0, .5, (255, 255, 0), 1, 16) for q, s in enumerate(('%d  one shot' % n, 'A', 'B'))]; cells.append(np.pad(np.vstack([hd, im]), ((0, 10), (0, 12), (0, 0)), constant_values=90)); key.append(dict(n=n, x=x, y=y, kind=kind, pair=pair, two=two, shot=sh[x, y]))
    mix = r.permutation(len(cells)); blank = np.full_like(cells[0], 90)
    for i in range(0, len(mix), 4): c = [cells[j] for j in mix[i:i + 4]]; c += [blank] * (4 - len(c)); cv2.imwrite(str(Q / ('blind/sheet-%02d.png' % (i // 4 + 1))), np.vstack([np.hstack(c[:2]), np.hstack(c[2:])])[..., ::-1])
    (Q / 'apart/key.json').write_text(json.dumps(key, indent=0)); print(len(key), 'cells')
else:
    key = json.loads((Q / 'apart/key.json').read_text()); an = json.loads(pathlib.Path(sys.argv[2]).read_text()); T = {}
    for k in key:
        b, why = an[str(k['n'])]; who = 'alike' if b == '-' else k['two']['AB'.index(b)]; print('%2d %s %d,%d %-12s %s shot %d: %-6s %s' % (k['n'], '/'.join(k['pair']), k['x'], k['y'], k['kind'], *k['shot'], who, why))
        if k['kind'] in ('again', 'same'): continue
        for g in (k['kind'], 'ALL'): t = T.setdefault(('/'.join(k['pair']), g), {}); t[who] = t.get(who, 0) + 1
    for q, t in sorted(T.items()): print(*q, t)
