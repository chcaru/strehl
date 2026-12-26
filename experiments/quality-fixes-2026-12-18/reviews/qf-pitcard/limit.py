"""The glint layer's limit at 2 and at 3 where it was built to refuse: the scarab's black ground, the dragonfly's wing; and the beetle.   python -B limit.py fold | judge
Fixed before the first fold. The cure of each subject, finished on the card with the window's own numbers, limit 2 and limit 3. For every px that 3 changes (over 1 DN and 2 %), joined within 6 px, 8 px or more:
 GHOST: over the place's changed px the limit of 3 is brighter than the BRIGHTEST of all kept planes there (each blurred by 2 px) by a quarter and 10 DN: light that no shot has.
 WRONG SHOT: at the sharp plane (most detail 1 to 4 px in the middle 24 px) the px are over 1.5 times and 10 DN brighter than that plane, and limit 2 was not. NEARER, FARTHER: rms of the steadied green from
 the sharp plane by a tenth, told a second time with the sharp plane chosen by the places round the changed px only (24 to 40 px off), so that the glint itself does not choose its judge.
 Must fail: limit 3 with the changed px doubled. Dark ground: px under 16 DN in limit 2 (blur 6 px) that gain over 2 DN."""
from lib import *
from scipy import ndimage as nd
RING, LIM = {'STREHL_GLINT_LAYER_RING': 'layer'}, 'STREHL_GLINT_LAYER_CONSERVE'
G = {'ground': (KEPT / '300be2a2eb35247acef07706', PITS | FIRST | RING, 'scarab'), 'dragonfly': (KEPT / 'dragonfly', PITS | FIRST, 'dragonfly'), 'beetle': (KEPT / 'beetle', PITS | FROM1 | RING, 'beetle')}
if sys.argv[1] == 'fold':
    import bench; from jobs import held, MINE
    with held('glint limit', short=False):
        for n, (folder, s, sub) in G.items():
            (OUT / n).mkdir(exist_ok=True)
            for lim in ('2', '3'):
                w = bench.Window(folder, MINE, HOME, 1); x, y, a, b = w._rect; w._place = [x + OFF, y + OFF, a - 2 * OFF, b - 2 * OFF]; own = json.loads((folder / 'window.json').read_bytes()).get('noise')
                more = {} if own else dict(measured=L / ('numbers-%s.json' % n), camera='ILCE-7CR:100')
                v = bench.finish(w, s | {LIM: lim}, on='card', filled_by=w.build, **more); np.save(OUT / n / ('limit-%s.npy' % lim), v.light); print(n, lim, [t[:200] for t in v.said.splitlines() if 'core samples' in t], flush=True)
    raise SystemExit
import lib; gb = lambda a, s: cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), s); steady = lambda g: 2 / np.sqrt(.404) * np.sqrt(np.maximum(g, 0) + 4.4)
for n, (folder, s, sub) in G.items():
    lib.KEPT, key = folder.parent, folder.name; x0, y0, WW, HH = frame(key); back = np.linalg.inv(matrix(sub).astype('f8')).astype('f4'); A, B = (((np.load(OUT / n / ('limit-%s.npy' % l)) @ back)[..., 1]).astype('f4') for l in '23'); u = 14848 if A.max() < 100 else 1; A, B = A * u, B * u
    d = B - A; m = (np.abs(d) > 1) & (np.abs(d) > .02 * A); lab, k = nd.label(nd.binary_dilation(m, np.ones((7, 7)))); size = np.bincount(lab[m], minlength=k + 1); P = []
    for i, b in enumerate(nd.find_objects(lab), 1):
        cy, cx = (b[0].start + b[0].stop) // 2, (b[1].start + b[1].stop) // 2
        if size[i] >= 8 and 48 <= cy < A.shape[0] - 48 and 48 <= cx < A.shape[1] - 48: q = np.s_[cy - 40:cy + 40, cx - 40:cx + 40]; P.append((cx, cy, q, m[q] & (lab[q] == i)))
    dark = gb(A, 6.) < 16; print('%s at %d,%d: %d px changed, %d places of 8 px or more; dark ground %d px, gains over 2 DN at %d; brighter %d px, darker %d' % (n, x0, y0, m.sum(), len(P), dark.sum(), (dark & (d > 2)).sum(), (m & (d > 0)).sum(), (m & (d < 0)).sum()), flush=True)
    top = [np.zeros((80, 80), 'f4') for _ in P]; near, far = ([(-1, 0, None)] * len(P) for _ in range(2)); yy, xx = np.indices((80, 80)) - 40; r = np.maximum(abs(yy), abs(xx)); mid, rim = r < 12, (r >= 24) & (r < 38)
    for kk in range(len(numbers(key))):
        g = plane(key, kk, (1,))[OFF:-OFF, OFF:-OFF, 0]
        for j, (cx, cy, q, on) in enumerate(P):
            c = g[q]; t = steady(c); e = (gb(t, 1.) - gb(t, 2.)) ** 2; np.maximum(top[j], gb(c, 2.), out=top[j])
            for best, w in ((near, mid), (far, rim)):
                if e[w].mean() > best[j][0]: best[j] = (e[w].mean(), kk, c.copy())
    R = []
    for (cx, cy, q, on), t, (_, k1, c1), (_, k2, c2) in zip(P, top, near, far):
        a, b = A[q], B[q]; e = lambda v, c: np.sqrt(((steady(v) - steady(c))[on] ** 2).mean()); f = b + b * on; ghost = lambda v: (gb(v, 2.)[on].mean() > 1.25 * t[on].mean() + 10); wrong = lambda v, c: v[on].mean() > 1.5 * c[on].mean() + 10
        R.append((x0 + OFF + cx, y0 + OFF + cy, on.sum(), ghost(b), ghost(f), wrong(b, c1) and not wrong(a, c1), wrong(b, c2) and not wrong(a, c2), e(b, c1) / max(e(a, c1), 1e-6), e(b, c2) / max(e(a, c2), 1e-6), e(f, c1) / max(e(a, c1), 1e-6), numbers(key)[k1], numbers(key)[k2], a[on].mean(), b[on].mean(), c1[on].mean(), c2[on].mean(), t[on].mean()))
    if not R: continue
    R = np.array(R, 'f8'); say = lambda c: 'nearer %d, even %d, farther %d' % ((R[:, c] < .9).sum(), ((R[:, c] >= .9) & (R[:, c] <= 1.1)).sum(), (R[:, c] > 1.1).sum())
    print('  ghosts %d (must fail: %d of %d) | brighter than the sharp plane %d, than the plane the surroundings choose %d | by the sharp plane: %s; by the surroundings: %s; must fail: %s' % (R[:, 3].sum(), R[:, 4].sum(), len(R), R[:, 5].sum(), R[:, 6].sum(), say(7), say(8), say(9)))
    for i in np.argsort(-np.maximum(R[:, 7], R[:, 8]))[:12]: v = R[i]; print('   %d,%d %d px: rms ratio %.2f by plane %d, %.2f by plane %d of the surroundings; light at 2 %.0f, at 3 %.0f, planes %.0f and %.0f, brightest %.0f%s' % (v[0], v[1], v[2], v[7], v[10], v[8], v[11], v[12], v[13], v[14], v[15], v[16], '  GHOST' if v[3] else ''))
