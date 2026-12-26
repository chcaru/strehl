"""What floor.py found, by colour, and where the merge lies between the least and the sharp shot.   python -B reddots.py <subject> [low-rule]
Prints for the false px (F >= 5) of each hue, and for px of the same lightness drawn by lot: merge / least of all planes, and merge / sharp shot, for red,
green and blue in camera colours. Share on the floor: the merge within 5 % of the least."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from false import *
from sides import hue, HUES

if __name__ == '__main__':
    mat.guard(1.9)
    s, v = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'low'
    X, Y = mat.corner(s)
    H, W = mat.shape(s)
    z = np.load(OUT / f'{s}-{v}.npz')
    i, j, F, D = z['i'], z['j'], z['F'], z['D']
    if s == 'dragonfly':
        shown = np.array(mat.seen(s, 'today' if v == 'low' else 'rule-no-layer'))
    else:
        dx, dy = mat.frame(s)
        shown = (mat.final(s, X - dx, Y - dy, W, H) >> 8).astype(np.uint8)
    ok = (i >= 4) & (j >= 4) & (i < H - 4) & (j < W - 4)
    i, j, F, D = i[ok], j[ok], F[ok], D[ok]
    n = np.mgrid[-4:5, -4:5]
    c = lab(DEC[shown[i[:, None, None] + n[0], j[:, None, None] + n[1]]])[..., 1:]
    c = c[:, 4, 4] - np.median(c.reshape(len(i), 81, 2), 1)
    h = hue(*c.T)
    bad = (F >= 5) & (F < 900)
    least = np.load(OUT / f'{s}-least.npy', mmap_mode='r')
    whole = mat._window(s).whole
    comp = np.load(OUT / f'{s}-comp.npy', mmap_mode='r')
    inv = np.linalg.inv(np.array(mat.MATRIX[s], 'f4').T)
    lit = (lab(DEC[shown[::5, ::5]])[..., 0] > .15).mean() * H * W
    print(s, v, 'px shown at L .15 or more %d; odd %d; false (F 5 or more) %d' % (lit, len(i), bad.sum()))

    def tell(name, a, b):
        m, l, t = whole[a, b], np.maximum(least[a, b], 1), np.maximum(comp[a, b] @ inv * mat.WHITE, 1)
        r = m / l
        print('  %-22s %5d px | merge over the least: %.2f %.2f %.2f | on the floor: %3.0f %3.0f %3.0f %% | merge over the sharp shot: %.2f %.2f %.2f' % (name, len(a), *np.median(r, 0), *(100 * (r < 1.05).mean(0)), *np.median(m / t, 0)))
    for k, name in enumerate(HUES):
        w = bad & (h == k)
        if w.sum() > 4:
            tell('false, ' + name, i[w], j[w])
            u = (F < 3) & (h == k)
            if u.sum() > 4:
                tell('true (F < 3), ' + name, i[u], j[u])
    L = z['L'][ok]
    rng = np.random.default_rng(4)
    a, b = rng.integers(4, H - 4, 200000), rng.integers(4, W - 4, 200000)
    q = lab(DEC[shown[a, b]])[:, 0]
    k = (q > np.quantile(L[bad], .25)) & (q < np.quantile(L[bad], .75))
    tell('any px as light', a[k], b[k])
    for name, w in (('all', bad), ('red', bad & (h == 0))):
        on, sc = np.zeros((H, W), np.uint8), np.zeros((H, W), 'f4')
        on[i[w], j[w]], sc[i[w], j[w]] = 1, np.minimum(D, F)[w]
        p = places(on, sc)
        q = [z_ for z_ in p if 300 <= z_[1] < W - 300 and 300 <= z_[2] < H - 300]
        print('  places', name, len(p), 'of which 300 px inside', len(q))
        np.save(OUT / f'places-{s}-{v}-{name}.npy', np.array(q))
        if name == 'red':
            for z_ in q[:20]:
                print('   %.0f  %d,%d  %d px' % (z_[0], z_[1] + X, z_[2] + Y, z_[3]))
