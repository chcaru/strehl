"""The covers of the grains on the old and the new picture by the hunters' measure, and which covers of the new have none of the old under them."""
from unlike import *
r = {}; lim = None
for c, f in (('base', CHOSEN['beetle']), ('new', str(next((Z / 'pic').glob('*-b-deep.tiff'))))):
    m = (cv2.imread(str(Z / ('data/beetle-%s/fill.png' % c)), 0) > 0).astype(np.uint8); B, q, bad, lim = wrong(tifffile.memmap(f, mode='r'), m, lim); r[c] = m; print(c, 'covers', len(q), 'of a wrong colour', int(bad.sum()), 'px', int(B.sum()), 'limits', lim); r[c + 'B'] = B
a, b = r['base'], r['new']; n, l = cv2.connectedComponents(b); n0, l0 = cv2.connectedComponents(a); print('new covers without an old one', n - 1 - (len(np.unique(l[a > 0])) - 1), '; old ones without a new', n0 - 1 - (len(np.unique(l0[b > 0])) - 1), 'px old, new, both', a.sum(), b.sum(), (a & b).sum())
n, l, st, mid = cv2.connectedComponentsWithStats((r['newB'] & ~cv2.dilate(r['baseB'].astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)).astype(np.uint8)); L = sorted([(int(st[i, 4]), int(mid[i][0]), int(mid[i][1])) for i in range(1, n)], reverse=True); print('wrong in the new and not in the old', L); json.dump([q[1:] for q in L[:14]], open(Z / 'list-beetle-wrongnew.json', 'w'))
