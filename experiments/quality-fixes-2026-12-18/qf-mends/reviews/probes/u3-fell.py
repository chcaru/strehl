"""Own search, colour by colour, over every px that moved, in the windows and outside: tops of the newer final (px over its ring, 6 steps or more; no smoothing, the grid not taken off) that a file holds
under four fifths of within 1 px. Asked of the new file and of the candidate without the grid. Zone: `third` where the new file is the third candidate (judged before), else `grid`. Kept: fell-both.json,
fell-nogrid.json. Control: 40 tops that the new file holds, each wiped in one colour in a copy: how many are named."""
from base3 import *
from bench import stripes; T = sys.modules['bench.stripes']; off = lambda q: np.clip(T.without((np.float32(q) / 65535) ** 1.1), 0, 1) ** (1 / 1.1) * 255
N, G, C3, C = (arr(q) for q in (NEWER, NOGRID, THIRD, BOTH)); own = grid_mask(); reach = cv2.dilate(own.astype(np.uint8), np.ones((25, 25), np.uint8))
def search(new, where, floor=6.):
    n, lab, st, _ = cv2.connectedComponentsWithStats(where); out = []; seen = 0
    for q in range(1, n):
        x, y, w, h = (int(v) for v in st[q, :4]); s = np.s_[max(y - 14, 0):y + h + 14, max(x - 14, 0):x + w + 14]; a, b = ff(np.float32(N[s]) / 257), ff(np.float32(new[s]) / 257); t = (a == mx(a)) & (a >= floor) & (lab[s] == q)[..., None]; seen += int(t.sum()); f = t & (mx(b) < .8 * a)
        if not f.any(): continue
        ga, gb = (mx(ff(off(v[s]))) for v in (N, new)); o = [mx(ff(np.float32(v[s]) / 257)) for v in (G, C3, C)]
        for i, j, c in np.argwhere(f):
            X_, Y_ = int(j) + s[1].start, int(i) + s[0].start; z = np.s_[max(Y_ - 7, 0):Y_ + 8, max(X_ - 7, 0):X_ + 8]; same = np.abs(np.asarray(C[z], np.int32) - C3[z]).max() <= 128
            out.append({'x': X_, 'y': Y_ + Y, 'c': int(c), 'newer': round(float(a[i, j, c]), 1), 'nogrid': round(float(o[0][i, j, c]), 1), 'third': round(float(o[1][i, j, c]), 1), 'new': round(float(o[2][i, j, c]), 1), 'off': [round(float(v[i, j, c]), 1) for v in (ga, gb)], 'zone': 'third' if same else 'grid'})
    return out, seen
D = np.load(O / 'moved.npy', mmap_mode='r'); mv = cv2.dilate((np.asarray(D) > .5).astype(np.uint8), np.ones((5, 5), np.uint8)); got, seen = search(C, mv); json.dump(got, open(O / 'fell-both.json', 'w'))
def places(l): a = np.zeros(D.shape, np.uint8); [cv2.circle(a, (r['x'], r['y'] - Y), 3, 1, -1) for r in l]; return cv2.connectedComponents(a)[0] - 1
g = [r for r in got if r['zone'] == 'grid']; print('the new file: tops asked', seen, 'fell', len(got), 'in', places(got), 'places; not as in the third candidate', len(g), 'in', places(g), 'places; of these still fallen with the grid taken off both', sum(r['off'][0] >= 4 and r['off'][1] < .8 * r['off'][0] for r in g))
gm = np.zeros(D.shape, np.uint8)
for y in range(0, len(gm), 512): gm[y:y + 512] = np.abs(np.asarray(G[y:y + 512], np.int32) - N[y:y + 512]).max(2) > 257
ng, seen = search(G, cv2.dilate(gm & reach, np.ones((5, 5), np.uint8))); json.dump(ng, open(O / 'fell-nogrid.json', 'w')); print('the candidate without the grid: tops asked', seen, 'fell', len(ng), 'in', places(ng), 'places; held again in the new file', sum(r['new'] >= .8 * r['newer'] for r in ng))
lot = np.random.default_rng(31); named = tried = 0; bins = {}
n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate((np.asarray(D) > 1).astype(np.uint8), np.ones((9, 9), np.uint8)))
for q in lot.permutation(np.arange(1, n)):
    if tried == 60: break
    x, y, w, h = (int(v) for v in st[q, :4]); s = np.s_[max(y - 14, 0):y + h + 14, max(x - 14, 0):x + w + 14]; a, b = ff(np.float32(N[s]) / 257), ff(np.float32(C[s]) / 257); t = np.argwhere((a == mx(a)) & (a >= 6) & (a < 60) & (mx(b) > .95 * a) & (lab[s] == q)[..., None]); t = [p for p in t if 8 < p[0] < a.shape[0] - 9 and 8 < p[1] < a.shape[1] - 9]
    if not len(t): continue
    i, j, c = t[lot.integers(len(t))]; v = np.array(C[s], np.float32); d = np.hypot(*np.mgrid[-6:7, -6:7]); z = np.s_[i - 6:i + 7, j - 6:j + 7, c]; soft = np.clip((3 - d) / 1.5, 0, 1); v[z] += soft * (np.minimum(v[z], v[z][(d > 2.8) & (d < 5.6)].mean()) - v[z]); k = mx(ff(v / 257))[i, j, c] < .8 * a[i, j, c]; tried += 1; named += bool(k); u = '6-10' if a[i, j, c] < 10 else '10-20' if a[i, j, c] < 20 else '20-60'; bins.setdefault(u, []).append(bool(k))
print('control: wiped in one colour', tried, 'named', named, {k: (sum(v), len(v)) for k, v in bins.items()})
