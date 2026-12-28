"""Every small light, 10 steps of 255 or more over the light round it (a top hat of 9 px, the grid taken off), that the candidate holds under four fifths of.
Asked of the changed px. Kept: out/fell.json [x, y (merge), height newer, candidate]. Also the other way round: lights that are new."""
from base import *
from bench import stripes; T = sys.modules['bench.stripes']
N, C, D = pic('newer'), pic('candidate'), np.load(O / 'moved.npy', mmap_mode='r'); E = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)); hat = lambda a: cv2.morphologyEx(cv2.GaussianBlur(a.max(2), (0, 0), .5), cv2.MORPH_TOPHAT, E)
lum = lambda q: (np.asarray(q, np.float32) / 65535) ** 1.1; back = lambda r: np.clip(r, 0, 1) ** (1 / 1.1) * 255
mv = (np.asarray(D) > 1).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(mv, np.ones((9, 9), np.uint8))); H, W = mv.shape; got = {'fell': [], 'new': []}; seen = 0
for i in range(1, n):
    x, y, w, h = (int(q) for q in st[i, :4]); s = np.s_[max(y - 12, 0):y + h + 12, max(x - 12, 0):x + w + 12]; a, b = (hat(back(T.without(lum(v[s])))) for v in (N, C)); m = (lab[s] == i) & (cv2.dilate(mv[s], np.ones((3, 3), np.uint8)) > 0)
    for name, p, q in (('fell', a, b), ('new', b, a)):
        near = cv2.dilate(q, np.ones((3, 3))); top = (p == cv2.dilate(p, np.ones((5, 5)))) & (p > 10) & m
        if name == 'fell': seen += int(top.sum())
        got[name] += [(int(c) + s[1].start, int(r) + s[0].start + Y, round(float(p[r, c]), 1), round(float(near[r, c]), 1)) for r, c in np.argwhere(top & (near < .8 * p))]
print('patches', n - 1, 'lights of 10 or more in them', seen, 'fell by over a fifth', len(got['fell']), 'of them by over a half', sum(g[3] < g[2] / 2 for g in got['fell']), '; new or higher by over a quarter', len(got['new']))
(O / 'fell.json').write_text(json.dumps(got)); old = json.loads((A / 'out/check-lights.json').read_text())['fell']; print('of the 50 of the author, named here within 2 px:', sum(any(np.hypot(o['x'] - g[0], o['y'] - g[1]) <= 2 for g in got['fell']) for o in old))
who, rows = parts(); print('mends that hold one', len({int(who[g[1] - Y, g[0]]) for g in got['fell']} - {-1}))
