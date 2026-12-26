"""Where no window is kept (legs, feelers), the cells whose shown light parts most between `cure` and `unset`; and the bare ground, by numbers.   python -B outside.py harsh|crossed"""
from lib import *
show = lambda n, t: lit(np.arange(65536, dtype='u2'), t)[seen(n)]        # by a table: the whole picture in floats is too much memory
c = sys.argv[1]; an = animal(c); a, b = (show(f'{c}-{v}', 0).astype('i2') for v in ('unset', 'cure')); d = np.abs(a - b).max(-1).astype('f4')
s = cv2.resize(d, (W // 40, H // 40), interpolation=cv2.INTER_AREA); m = cv2.resize(an.astype('f4'), (W // 40, H // 40), interpolation=cv2.INTER_AREA) > .3; yy, xx = np.indices(s.shape) * 40 + 20
out = np.ones_like(m)
for x, y in CENTRES: out &= ~((np.abs(xx - x) < 1630) & (np.abs(yy - y) < 1630))
print(c, 'cells of the animal', m.sum(), 'outside the windows', (m & out).sum(), 'mean change inside %.3f outside %.3f' % (s[m & ~out].mean(), s[m & out].mean())); P = []
for i in np.argsort(-np.where(m & out, s, -1), axis=None):
    y, x = yy.flat[i], xx.flat[i]
    if all(max(abs(x - p[0]), abs(y - p[1])) > 200 for p in P): P.append([int(x), int(y), f'outside the windows, {s.flat[i]:.1f} of 255'])
    if len(P) == 8: break
(OUT / f'outside-{c}.json').write_text(json.dumps(P)); print(P)
for t in (0, 2):
    A, B = (show(f'{c}-{v}', t) for v in ('unset', 'cure')); g = ~cv2.dilate(an.astype('u1'), np.ones((81, 81), 'u1')).astype(bool); print('ground,', t, 'stops up: middle, 99 %, greatest of unset', [np.percentile(A[g], q) for q in (50, 99, 100)], 'cure', [np.percentile(B[g], q) for q in (50, 99, 100)])
    e = (B.astype('i2') - A).max(-1); e[~g] = 0; n, L, st, ce = cv2.connectedComponentsWithStats((e > 2).astype('u1')); o = np.argsort(-st[1:, 4])[:6] + 1; print('   brighter by over 2:', int((e > 2).sum()), 'px, by over 5:', int((e > 5).sum()), 'greatest', int(e.max()), 'largest pieces (x, y, w, h, px)', st[o].tolist())
    if t: cv2.imwrite(str(ME / 'sheets' / f'ground-{c}.png'), np.hstack([cv2.resize(v, (W // 8, H // 8), interpolation=cv2.INTER_AREA)[..., ::-1] for v in (A, B)]))
    else: cv2.imwrite(str(ME / 'sheets' / f'whole-{c}.png'), np.hstack([cv2.resize(v, (W // 8, H // 8), interpolation=cv2.INTER_AREA)[..., ::-1] for v in (A, B)]))
