"""Question 4, the black ground. The rule of arms.py (under 8 DN, 20,000 px in one piece) finds none in these windows. RULE for the darkest
flat light there is, fixed before the first run: px 256 px or more inside my folds, today's green blurred by 6 px under 16 DN, in one piece of
2,000 px or more, all such pieces, and no square of 32 px with real drawing (places.py) in them. Rings from the piece's edge; the worst ring of
the three colours' mean change. The line is 0.1 DN. Must-fail: today lifted by 0.2 DN within 8 px of the edge.
    python -B ground.py <subject> 16 256 <arm> ...
The pit lane's own ground (under 8 DN) lies nearer to the cut: ask for it with 8 32; it is then named with its inset."""
from common import *
import places as P
from folds import folder, slug
from scipy import ndimage as nd
name, UNDER, INSET, *arms = sys.argv[1:]
UNDER, INSET = float(UNDER), int(INSET)
f, OFF = folder(name), 256
z = np.load(f / 'squares.npz')
today = np.load(f / 'today.npy')
H, W = today.shape[:2]
soft = P.gb(np.ascontiguousarray(today[..., 1]), 6.)
real = z['real'].repeat(32, 0).repeat(32, 1)[OFF:OFF + H, OFF:OFF + W]
real = np.pad(real, ((0, H - real.shape[0]), (0, W - real.shape[1])))
g = (soft < UNDER) & ~real
g[:INSET] = g[-INSET:] = False
g[:, :INSET] = g[:, -INSET:] = False
lab, n = nd.label(g)
size = np.bincount(lab.ravel(), minlength=n + 1)
size[0] = 0
g = (size >= 2000)[lab]
if os.environ.get('LARGEST'):                                                   # the bare ground alone
    g = lab == size.argmax()
print(name, 'dark flat light: %d px in %d pieces, the largest %d, middle %.1f DN' % (g.sum(), (size >= 2000).sum(), size.max(), np.median(today[..., 1][g]) if g.any() else 0))
if g.any():
    d = nd.distance_transform_edt(g)
    rings = [(lo, hi, g & (d > lo) & (d <= hi)) for lo, hi in ((0, 8), (8, 16), (16, 32), (32, 64), (64, 1e9))]
    for a in (*arms, 'must fail'):
        diff = today * 0 + .2 * (d <= 8)[..., None] if a == 'must fail' else np.load(f / (slug(a) + '.npy')) - today
        m = [(max((float(diff[..., c][r].mean()) for c in range(3)), key=abs), '%d to %d px' % (lo, min(hi, 999))) for lo, hi, r in rings if r.sum() > 300]
        w = max(m, key=lambda v: abs(v[0]))
        print('  %-14s worst ring %+.3f DN at %s; the innermost %+.3f DN' % (a, *w, m[-1][0]))
    print('  each piece: size, middle, and its outermost 8 px by arm (green)')
    w = opened(name).wide
    x0, y0, _, _ = corner(w)
    pic = {a: np.load(f / (slug(a) + '.npy'), mmap_mode='r')[..., 1] for a in arms}
    for k in np.argsort(-size)[:8]:
        if size[k] >= 2000:
            s = lab == k
            i, j = np.argwhere(s & (d == d[s].max()))[0]
            r = s & (d <= 8)
            print('   %6d px round %d,%d: today %.2f DN; ' % (size[k], x0 + OFF + j, y0 + OFF + i, today[..., 1][r].mean()) + ', '.join('%s %+.2f' % (a, (v[r] - today[..., 1][r]).mean()) for a, v in pic.items()))
