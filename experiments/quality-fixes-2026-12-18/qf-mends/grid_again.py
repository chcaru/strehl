"""The cells of the grid before and after the small round, by three counts: python -B grid_again.py [both-3]   (after: out/finished-both-2.npy, or the one named, and what it was made from)

The call; the first reader's rule in the frame of the file, as qf-stripes counts; and the same rule in the frame of `through`, 44 columns off, as the reviewer of this lane counts, by the mean and in each colour.
Both sample a cell of 8 px at its middle, and 44 is no multiple of 8: so they look at other px, and their counts differ."""
from both_check import *                                                        # noqa: F403
from bench import stripes
k3 = np.float32([-1, 2, -1]) / 4


def rule(a, each=False):
    """The reviewer's own writing of the rule (reviews/probes/r19-grid.py), over any finished picture."""
    white = float(np.percentile(((np.asarray(a[::23, ::23], np.float32) / 65535) ** 1.1).mean(-1), 95))
    got = set()
    for y in range(0, len(a), 512):
        lo, hi = max(y - 8, 0), min(y + 520, len(a))
        v = (np.asarray(a[lo:hi], np.float32) / 65535) ** 1.1
        lit = cv2.blur(v.mean(-1), (9, 9)) > .12 * white
        for c in [v.mean(-1)] + [np.ascontiguousarray(v[..., i]) for i in range(3)] * each:
            for ax in (1, 0):
                h = cv2.filter2D(c, -1, k3[None] if ax else k3[:, None], borderType=cv2.BORDER_REFLECT_101)
                s = np.float32(1 - 2 * (np.arange(c.shape[ax]) % 2))
                up, q, mid = np.abs(cv2.blur(h * (s[None] if ax else s[:, None]), (9, 9))), np.sqrt(np.maximum(cv2.blur(h * h, (9, 9)), 1e-12)), cv2.blur(c, (9, 9))
                got |= {(int(j * 8 + 4), int(i * 8 + 4 + lo)) for i, j in np.argwhere(((up > .02 * np.maximum(mid, 1e-4)) & (up > .75 * q) & lit)[4::8, 4::8])}
    return got


if __name__ == '__main__':
    cells, frames = {}, {}
    last = (sys.argv[1:] or ['both-2'])[0]
    before = {'both-2': 'both', 'both-3': 'both-2'}[last]
    for name in ('newer', before, last):
        a = np.asarray(file(name))
        wide_ = np.pad(a, ((0, 0), (X, 0), (0, 0)))                             # the file's frame at the left; what lies at its right is black
        cells[name] = {'the call': {(c['x'], c['y']) for c in stripes(a).cells}, 'the call, in the file\'s frame': {(c['x'] - X, c['y']) for c in stripes(wide_).cells},
                       'the first reader\'s rule, in the file\'s frame': {(x - X, y) for x, y in rule(wide_)}, 'the same in the frame of through': rule(a), 'and in each colour': rule(a, True)}
        del a, wide_
    for how in cells['newer']:
        n, b, c = (cells[q][how] for q in ('newer', before, last))
        print(f'{how}: newer {len(n)}, before the round {len(b)}, after {len(c)}; new', [(x, y - Y) for x, y in c - b], 'gone', [(x, y - Y) for x, y in b - c])
