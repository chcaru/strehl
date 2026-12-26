"""Two prices of the glint layer, as shown.
    python -B cores.py <subject>
Core colour: a copy of the reviewer's round3/corecolour.py for this lane's arms: the arm's brightest 3 x 3 px within 6 px of a glint against the single shot's own, as developed.
Square boxes: round the 200 smallest glints of the subject (area over half the top, in the single shot), the px between 3 and 9 px from the core: how far the arm lies off the shot, and the share of these px that lie over 40 of 255 above it."""
sys_ = __import__('sys')
exec(open(__import__('pathlib').Path(__file__).with_name('places.py'), encoding='utf-8').read().split("if __name__ == '__main__':")[0])
name = sys.argv[1]
b3 = lambda v: cv2.blur(np.ascontiguousarray(v), (3, 3))
if name == 'beetle':
    z = np.load(OUT / name / 'glints.npz')
    P, cuts = z['P'], z['cuts']
else:
    P = np.load(R3 / name / 'found.npz')['P']
    cuts = np.zeros((len(P), 96, 96, 3), 'f4')
    for f in (R3 / name / 'part').glob('*.npz'):
        z = np.load(f)
        if len(z['which']):
            cuts[z['which']] = z['cuts']
P, C = np.array([(*upright(name, i, j), q) for i, j, q in P]), np.rot90(cuts, axes=(1, 2))
X, Y = corner(name)
_, _, w, h = (2 * v for v in head(name)['rect'])
S = photograph(name)
in_ = [k for k in range(len(P)) if 20 < P[k, 0] - X < h - 20 and 20 < P[k, 1] - Y < w - 20 and C[k].any()]


def core(v):
    g = b3(v)
    m = np.full_like(g, -1)
    m[6:19, 6:19] = g[6:19, 6:19]
    return np.unravel_index(m.argmax(), g.shape)


def area(k):
    g = b3(C[k][..., 1])
    i, j = np.unravel_index(g[42:54, 42:54].argmax(), (12, 12))
    lab, _ = nd.label(g >= g[42 + i, 42 + j] / 2)
    return (lab == lab[42 + i, 42 + j]).sum()


sizes = {k: area(k) for k in in_}
some = [k for k in np.random.default_rng(3).permutation(len(P))[:70] if k in sizes]
small = sorted(in_, key=lambda k: (sizes[k], k))[:200]
with render.held('cores-' + name, 14):
    shot = {k: drawn(name, S, laid([(P[k, 0] - 48, P[k, 1] - 47, C[k])]), (P[k, 0] - 12, P[k, 1] - 12, 25, 25), 'as developed').astype('f4') for k in {*some, *small}}
print(name, 'the small glints: %d to %d px' % (sizes[small[0]], sizes[small[-1]]))
r = np.hypot(*np.mgrid[-12:13, -12:13])
ring = (r >= 3) & (r <= 9)
for a in ARMS[name]:
    V, A, E, B_ = seen(name, a, 'as developed'), up(arm(name, a)), [], []
    for k in some:
        x, y = P[k, 0] - X, P[k, 1] - Y
        j, i = core(C[k][35:60, 36:61, 1])
        s = shot[k][j - 1:j + 2, i - 1:i + 2].mean((0, 1))
        j, i = core(A[y - 12:y + 13, x - 12:x + 13, 1])
        e = V[y - 12:y + 13, x - 12:x + 13].astype('f4')[j - 1:j + 2, i - 1:i + 2].mean((0, 1)) - s
        E.append([*e, np.abs(e).max()])
    for k in small:
        x, y = P[k, 0] - X, P[k, 1] - Y
        d = (V[y - 12:y + 13, x - 12:x + 13].astype('f4') - shot[k]).mean(2)[ring]
        B_.append((np.abs(d).mean(), (d > 40).mean(), (d < -40).mean()))
    E, B_ = np.array(E), np.array(B_)
    print('%-18s %d cores: off the shot by %.0f of 255 at the middle, over 25 at %d; red, green, blue %+.0f %+.0f %+.0f | round %d small glints: off by %.1f; %.1f %% of the px over 40 above, %.1f %% below; glints with a tenth of the ring above: %d' % (a, len(E), np.median(E[:, 3]), (E[:, 3] > 25).sum(), *np.median(E[:, :3], 0), len(small), B_[:, 0].mean(), 100 * B_[:, 1].mean(), 100 * B_[:, 2].mean(), (B_[:, 1] > .1).sum()), flush=True)
