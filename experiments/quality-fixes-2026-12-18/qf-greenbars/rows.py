"""rows.py WINDOW MAP.txt CUT.npz MOVEMENT.json [every] : made AFTER the lines were read. The camera writes one blue row of the sensor in six with values that it works out from the px round them
(crates/strehl-core/profiles/ilce-7cr.toml, filled_sites). Do the bars lie on those rows? Three kinds of blue row: filled; of the same rest of six but not filled; all others."""
import collections, json, pathlib, sys, tomllib
import numpy as np
root = pathlib.Path(__file__).resolve().parents[3]; sys.path.insert(0, str(root / 'scripts')); from bench import window
import four
FILLED = np.array(tomllib.loads((root / 'crates/strehl-core/profiles/ilce-7cr.toml').read_text('utf-8'))['filled_sites']['rows']) - 20       # rows of the active area
M = np.float32([[2.87, -.34, -.17], [-.26, 1.89, -.24], [-.8, -1.28, 3.86]]); KIND = ('filled', 'same rest, not filled', 'all others'); every = int(sys.argv[5]) if len(sys.argv) > 5 else 1
raw = lambda s: (lambda r: np.where(r % 2 == 1, r, r - 1))(np.rint(s).astype(int)); kind = lambda r: np.where(np.isin(r, FILLED), 0, np.where(r % 6 == 1, 1, 2)); at = four.placed(sys.argv[2])
mv = json.load(open(sys.argv[4]))
def ones(L): return {way: [int(v) for v in np.bincount([int(kind(raw(np.array([four.source(at[b['plane']], b['x'], b['y'], True)[1]])))[0]) for b in L if b['way'] == way], minlength=3)] for way in ('upright', 'level')}
print(KIND, '; by lot one in six is filled'); X = [b for b in mv['bars'] if b['has']]; print('bars', ones(X), '; of them with s of 1.5 or more', ones([b for b in X if b['s'] >= 1.5]), '; like lights', ones(mv['like']))
w = window(sys.argv[1]); w = getattr(w, 'wide', w); x0, y0 = w.where(0, 0); h, wd = w.shape; C = collections.defaultdict(lambda: np.zeros(3, np.int64))
for n in range(0, len(w.numbers), every):
    v = np.maximum(np.asarray(w.planes[n], np.float32) @ M, 1); q = v[..., 1] / np.maximum(v[..., 2], 20); B = v[..., 2]; t = at[int(w.numbers[n])]
    sy = np.array([four.source(t, x0 + j, 0, True)[1] for j in range(wd)])[1:-1]; near = abs(sy - np.rint(sy)) < .25; k = kind(raw(sy)); l, a, r = q[:, :-2], q[:, 1:-1], q[:, 2:]
    lit = np.minimum(B[:, :-2], B[:, 2:]) > 1000; up = a / np.maximum(np.maximum(l, r), .02); dn = np.minimum(l, r) / np.maximum(a, .02); g = lit & (a > 1) & (l < 1) & (r < 1)
    for e in range(3):
        m = near & (k == e)
        for name, z in (('lights', lit), ('green bar px, s 1.1 up', g & (up >= 1.1)), ('green bar px, s 1.5 up', g & (up >= 1.5)), ('green bar px, s 2 up', g & (up >= 2)), ('the other way: bluer than both by 1.5', lit & (dn >= 1.5))): C[name][e] += int(z[:, m].sum())
for name, c in C.items(): print(f'{name:38}', c.tolist(), '' if name == 'lights' else '; in a million lights ' + ', '.join('%.1f' % v for v in 1e6 * c / C['lights']))
# made: a clean light, four shots, nothing moved, the blue row through its middle filled from the four nearest blue px of the same shot
z = np.load(sys.argv[3]); S, num = z['S'], [int(v) for v in z['numbers']]; P = json.load(open(sys.argv[3].replace('.npz', '.json')))['places']; nb = len(mv['bars'])
def filled(p):
    """The middle px lies on an odd row and column of the sensor. In every third blue row blue comes from the blue two px along and two rows up and down in the same shot: in the plane that is the blue two px off, of both rows that the row feeds."""
    l = np.rot90(p, -1).astype(float).copy(); b = l[..., 2]; f = (b[2:-2, :-4] + b[2:-2, 4:] + b[:-4, 2:-2] + b[4:, 2:-2]) / 4; c = l.shape[0] // 2; o = b.copy()
    for r in range(2, len(b) - 2):
        if (r - c) % 6 in (0, 1): o[r, 2:-2] = f[r - 2]
    l[..., 2] = o; return np.rot90(l, 1)
def q1(c, i, j): v = np.maximum(c[i, j] @ M, 1); return v[1] / max(v[2], 20)
def has(c, way, i, j): a = q1(c, i, j); n = (q1(c, i, j - 1), q1(c, i, j + 1)) if way == 'upright' else (q1(c, i - 1, j), q1(c, i + 1, j)); return a / max(*n, .02) >= 1.1 and a > 1
got = collections.Counter(); N = 0
for m in range(nb, len(P)):
    p = S[num.index(mv['like'][m - nb]['plane']), m]; bars = lambda c: {w for w in ('upright', 'level') if any(has(c, w, 16 + a, 16 + b) for a in range(-2, 3) for b in range(-2, 3))}
    if bars(p): continue
    N += 1; got.update(bars(filled(p)))
print('made: clean lights', N, '; with their middle row filled, a bar at', dict(got))
