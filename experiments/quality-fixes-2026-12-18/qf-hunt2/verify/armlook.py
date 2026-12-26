"""To look with.   python armlook.py new <subject> <arm> | rows
new: the greatest patches that an arm ADDS (red, extra light, missing light), as a sheet to look at: sharp shot, today, the arm, all finished light and one display.
rows: one crop row for each fault, sharp shot, today and the two best arms, into this folder."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
from arms import *

NETS = (4288, 5317), (4214, 4915), (4486, 5342), (4077, 4535)        # the hunters' net places that lie in the smaller window
STOPS = {'dragonfly': .5, 'beetle': 2., 'scarab': 1.}


def fin(s, arm, x, y, r):
    X, Y = mat.corner(s); i, j = y - Y - OFF, x - X - OFF; a = np.load(LOST / s / f'finished-{arm}.npy', mmap_mode='r'); i, j = max(min(i, a.shape[0] - r), r), max(min(j, a.shape[1] - r), r)
    return np.array(a[i - r:i + r, j - r:j + r]), (j + X + OFF, i + Y + OFF)


def cells(s, x, y, arms, r=60, st=None):
    st = STOPS[s] if st is None else st; out = [fin(s, a, x, y, r) for a in arms]; cx, cy = out[0][1]
    return [mat.show(mat.shot(s, mat.sharp(s, x, y), cx - r, cy - r, 2 * r, 2 * r), st)] + [mat.show(a, st) for a, _ in out]


def new(s, arm):
    R = Rules(s); T, A = fold(s, 'today'), fold(s, arm); (Va, Sa), (V, S) = R.veil(T), R.veil(A); found = []
    for name, now, was, f, least in (('extra', V > 12, Va > 12, 2, 5), ('missing', S > 25, Sa > 25, 2, 5), ('red', R.red(A), R.red(T), 1, 4)):
        B, n, lab = patches(now, least); w = wide(was, 2 if f == 2 else 4); q = []
        for k in np.unique(lab[B]):
            m = lab == k
            if not (m & w).any(): i, j = np.argwhere(m).mean(0); q.append((int(m.sum()) * f * f, name, int(j * f) + R.X, int(i * f) + R.Y))
        found += sorted(q)[::-1][:3]
    print(s, arm, found); rows = []
    for n, name, x, y in found: rows.append(mat.row(cells(s, x, y, ('today', arm)), ['%s %d,%d %d' % (name, x, y, n), 'today', arm], 2))
    if rows: k = (len(rows) + 1) // 2; a, b = np.vstack(rows[:k]), rows[k:]; b = np.vstack(b) if b else np.zeros_like(a[:1]); b = np.pad(b, ((0, a.shape[0] - b.shape[0]), (0, 0), (0, 0))); cv2.imwrite(str(OUT / f'new-{s}-{arm}.png'), np.hstack([a, b])[..., ::-1])


def named(f, s):
    """Every named place of one fault under five arms, to look at (scratch only)."""
    P = {'h2-2': VIOLET, 'net': {'scarab': NETS}}.get(f) or PLACES[f]; arms = 'today', 'haze', 'haze-from-1', 'pits', 'one-exposure'; r = 40 if f in ('h2-2', 'net') else 64
    if s == 'beetle' and f == 'h5-4': r = 90
    rows = [mat.row(cells(s, x, y, arms, r, 2. if f == 'net' else None), ['shot %d,%d' % (x, y)] + list(arms), 3 if r < 60 else 2) for x, y in P[s]]
    cv2.imwrite(str(OUT / f'named-{f}-{s}.png'), np.vstack(rows)[..., ::-1])


def netplaces(s='scarab'):
    """Net px (2 codes at 2 stops up, same less opposite sign) within 32 px of each named place, finished picture."""
    X, Y = mat.corner(s)
    for a in ('today', 'haze', 'haze-from-1', 'pits', 'one-exposure', 'per-level'):
        A = np.array(np.load(LOST / s / f'finished-{a}.npy', mmap_mode='r'), 'f4'); p, o, _ = net.score(net.codes(A, 2.), 2)
        print('%-13s' % a, '  '.join('%s %4d less %3d' % ((x, y), p[b].sum(), o[b].sum()) for x, y in NETS for b in [np.s_[y - Y - OFF - 32:y - Y - OFF + 32, x - X - OFF - 32:x - X - OFF + 32]]), flush=True)


ROWS = (('h1-1', 'beetle', 4914, 2962, 48, 2., ('today', 'haze-from-1', 'pits')), ('h2-2', 'scarab', 4989, 5615, 40, 1.5, ('today', 'haze', 'pits')), ('h5-1', 'dragonfly', 1824, 3471, 64, .5, ('today', 'haze-from-1', 'pits')),
        ('h5-2', 'dragonfly', 2843, 3018, 64, .5, ('today', 'haze', 'pits')), ('h5-4', 'beetle', 3759, 3168, 90, 2., ('today', 'haze-from-1', 'pits')), ('net', 'scarab', 4288, 5317, 40, 2., ('today', 'one-exposure', 'pits')))


def rows():
    n = 0
    for f, s, x, y, r, st, arms in ROWS:
        im = mat.row(cells(s, x, y, arms, r, st), ['sharp shot'] + [a if a == 'today' else 'pits (two-reads)' if a == 'pits' else a for a in arms], 4 if r <= 40 else 3 if r < 60 else 2)
        q = pathlib.Path(__file__).with_name(f'arms-{f}.jpg'); cv2.imwrite(str(q), im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90]); n += q.stat().st_size; print(q.name, im.shape, q.stat().st_size)
    print('in all', n)


if __name__ == '__main__':
    mat.guard(2.4)
    globals()[sys.argv[1]](*sys.argv[2:])
