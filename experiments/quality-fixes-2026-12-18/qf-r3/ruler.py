"""Line 3.1: a ruler that tells a straight side from a ragged one, and a hard one from a soft one.

    python -B ruler.py try       the slab in the file, without its mend and in both shots; 16 made sides (seed 506); 40 sides
                                 of true drawing in the shots by lot (seed 507)

A side is read in the picture's own px, with nothing turned or sampled anew: one that runs more up and down than across is
followed row by row, the others column by column. In each row the light falls from the middle of the px 5 to 16 before
the place to the middle of those 5 to 13 behind it; the side lies where half of it has fallen, read between two px, in green,
after a blur over 3 rows. All in steps of 255, after the look."""
import sys

import states as t
from states import cv2, np, s

ROWS, STRAY, HARD, FALL = 10, .4, 12, 8                                         # rows in one line; px off it; steps from px to px; the least whole fall
BEFORE, BEHIND, ROOM = 16, 13, 17                                               # px read before and behind a place; px that a picture must have round what is asked


def views(v):
    """The four ways that a side can lie: the picture turned so that the side runs down and the light falls to the right, and the way back to (row, column)."""
    h, w = v.shape
    return (('falls right', v, lambda i, j: (i, j)), ('falls left', v[:, ::-1], lambda i, j: (i, w - 1 - j)),
            ('falls down', v.T, lambda i, j: (j, i)), ('falls up', v[::-1].T, lambda i, j: (h - 1 - j, i)))


def crossings(v):
    """Of a picture whose light falls to the right: for each row [(column of the half fall, the whole fall)]."""
    g = cv2.GaussianBlur(np.float32(v), (1, 3), 0)
    look = np.lib.stride_tricks.sliding_window_view(g, BEFORE + BEHIND + 1, 1)   # of column j + BEFORE
    high, low = np.median(look[..., :BEFORE - 4], -1), np.median(look[..., BEFORE + 5:], -1)
    here, after = look[..., BEFORE], look[..., BEFORE + 1]
    half = (high + low) / 2
    on = (high - low >= FALL) & (here >= half) & (after < half)
    out = []
    for i in range(len(g)):
        j = np.flatnonzero(on[i])
        out.append([(float(q + BEFORE + (here[i, q] - half[i, q]) / max(here[i, q] - after[i, q], 1e-3)), float(high[i, q] - low[i, q])) for q in j])
    return out


def chains(some, step=1.6):
    """Sides: runs of rows whose crossings follow each other by at most 1.6 px. [(first row, [columns])]"""
    done, live = [], []
    for i, row in enumerate(some):
        free, still = [q for q, _ in row], []
        for a, cols in live:
            d = [abs(q - cols[-1]) for q in free]
            if d and min(d) <= step:
                cols.append(free.pop(int(np.argmin(d))))
                still.append((a, cols))
            else:
                done.append((a, cols))
        live = still + [(i, [q]) for q in free]
    return [c for c in done + live if len(c[1]) >= 4]


def longest(cols):
    """The most rows in a row that lie within STRAY px of one straight line: (rows, the first of them, slant, column at the first)."""
    best, n, a = (0, 0, 0., 0.), len(cols), 0
    cols = np.array(cols)
    while a < n - best[0]:
        m = max(best[0] + 1, 3)
        while a + m <= n:
            k = np.arange(m)
            p = np.polyfit(k, cols[a:a + m], 1)
            if np.abs(cols[a:a + m] - np.polyval(p, k)).max() > STRAY:
                break
            best = (m, a, float(p[0]), float(p[1]))
            m += 1
        a += 1
    return best


def steep(v, a, cols, reach=5):
    """The middle of the rows' highest fall from one px to the next, within 5 px of the side."""
    out = []
    for i, q in enumerate(cols):
        j = int(round(q))
        r = v[a + i, max(j - reach, 0):j + reach + 1]
        out.append(float(-np.diff(r).min()))
    return float(np.median(out))


def sides(v, least=ROWS):
    """All sides of a picture in green, `least` rows or more: how many rows of it are straight, how steep it is there, and where."""
    out = []
    for way, w, back in views(np.float32(v)):
        for a, cols in chains(crossings(w)):
            if len(cols) < least:
                continue
            m, b, slant, first = longest(cols)
            run = cols[b:b + m]
            out.append({'way': way, 'rows': len(cols), 'straight': m, 'steep': round(steep(w, a + b, run), 1), 'steep, whole': round(steep(w, a, cols), 1), 'slant': round(slant, 2),
                        'px': [back(a + b + i, q) for i, q in enumerate(run)], 'all px': [back(a + i, q) for i, q in enumerate(cols)]})
    return out


straight = lambda q: q['straight'] >= ROWS
hard = lambda q: q['steep'] >= HARD


def touching(some, i, j, r):
    """Those of the sides that come within r px of a place, the one that is straight over most rows first."""
    return sorted((q for q in some if min(np.hypot(a - i, b - j) for a, b in q['all px']) <= r), key=lambda q: -q['straight'])


green = lambda codes: np.float32(codes[..., 1]) / 257


def slab():
    x, y, w = t.PLACES[5]
    box, some = t.around(x, y), {}
    c = s.square(box)
    some['file'] = s.shown(box)
    some['no mend'] = t.look(s.lay(s.lay(s.up[c], c, s.grid), c, []), box)
    for n in t.PAIR[5]:
        some[f'shot {n}'] = t.look(s.plane(w, box, n), box)
    for n, v in some.items():
        got = touching(sides(green(v), 4), 50, 50, 8)
        got = [q for q in got if q['way'] in ('falls right', 'falls left')]
        print('slab,', n, [(q['way'], 'rows', q['rows'], 'straight', q['straight'], 'steep', q['steep']) for q in got[:3]], flush=True)


def calm(rng, g, name, n, r=40):
    """Places by lot on the animal, off hands' work and glints, whole squares of r px to each side."""
    (x0, y0), out = g['corner'], []
    h, w = g['light'].shape
    while len(out) < n:
        i, j = int(rng.integers(90, h - 90)), int(rng.integers(90, w - 90))
        if g['busy'][i, j] > r + 10 and g['glint'][i, j] > r and not g['black'][i - r:i + r, j - r:j + r].any() and all(np.hypot(i - a, j - b) > 2 * r for a, b in out):
            out.append((i, j))
    return [(j + x0 + t.X, i + y0 + t.Y) for i, j in out]


def made(grounds):
    """Straight or ragged, hard or soft, four of each, every other one slanting by 10 to 30 degrees, on the finished picture's own skin."""
    rng, right, R = np.random.default_rng(506), 0, 40
    at = calm(rng, grounds['one'], 'one', 8) + calm(rng, grounds['two'], 'two', 8)
    for k, (x, y) in enumerate(at):
        line, crisp = k % 2 == 0, k // 2 % 2 == 0
        v = green(np.asarray(s.file[y - R:y + R, x - R:x + R]))
        slant = np.tan(np.radians(rng.uniform(10, 30))) * rng.choice([-1, 1]) if k // 4 % 2 else 0.
        i, j = np.indices(v.shape, np.float32)
        ragged = 0 if line else cv2.GaussianBlur(np.float32(rng.normal(size=(2 * R, 1))), (1, 0), 0, sigmaY=1.2)[:, 0]
        ragged = ragged if line else ragged / ragged.std() * 1.2
        rim = R + slant * (np.arange(2 * R) - R) + ragged
        side = 1 / (1 + np.exp((j - np.float32(rim)[:, None] if not np.isscalar(rim) else j - rim) / (.35 if crisp else 2.2)))
        long = np.clip(12.5 - np.abs(i - R), 0, 1)                              # 24 rows of it
        v = v + side * long * 45 - 0
        if k // 8:
            v = v.T
        got = touching(sides(v, 6), R, R, 3)
        got = [q for q in got if (q['way'] in ('falls down', 'falls up')) == bool(k // 8)]
        said = (bool(got and straight(got[0])), bool(got and hard({'steep': got[0]['steep, whole']})))
        right += said == (line, crisp)
        print('made', (x, y), 'straight' if line else 'ragged', 'hard' if crisp else 'soft', 'slant', round(float(slant), 2), '| said', said, [(q['rows'], q['straight'], q['steep, whole']) for q in got[:2]], 'right' if said == (line, crisp) else 'WRONG', flush=True)
    print('made sides right in both words', right, 'of 16, bar 14')


def true(grounds):
    """Hard sides of 10 rows or more in a sharp shot, by lot: how many are straight."""
    import specks
    rng, got, seen = np.random.default_rng(507), [], 0
    some = [(n, *q) for n in s.windows for q in specks.in_order(n)]
    for n in rng.permutation(len(some)):
        name, k, x, y = some[n]
        g, (x0, y0) = grounds[name], grounds[name]['corner']
        if g['busy'][y + 20 - y0, x + 20 - x0] < 60:
            continue
        box = t.around(x + 20 + t.X, y + 20 + t.Y)
        if not t.reaches(name, box):
            continue
        v = green(t.look(s.plane(name, box, s.windows[name].numbers[k]), box))
        here = [q for q in sides(v) if hard({'steep': q['steep, whole']})]
        seen += 1
        if here:
            got.append((name, x, y, here[int(rng.integers(len(here)))]))
        if len(got) == 40:
            break
    print('sides of true drawing', len(got), 'from', seen, 'squares; straight', sum(straight(q[-1]) for q in got), 'bar: at most 4; rows', sorted(q[-1]['straight'] for q in got), flush=True)


if __name__ == '__main__':
    slab()
    import lots
    made(lots.grounds)
    true(lots.grounds)
