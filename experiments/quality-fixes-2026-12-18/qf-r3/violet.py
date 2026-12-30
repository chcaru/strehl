"""Line 4.1, the number beside the hands: how violet the patch at 4008 to 4036 by 4629 to 4648 is in each state.

    python -B violet.py

Violet: the middle over the box of (red + blue) / 2 less green, in steps of 255 after the look. The input that must fail: the
same box at 20 calm places by lot (seed 509) whose skin is as dark in the file, to within a fifth. The patch must stand over
all of them, in each state that is said to have it."""
import specks
import states as t
from states import np, s
import lots

SIZE, N = (28, 19), 100
box_of = np.s_[N // 2 - SIZE[1] // 2:N // 2 - SIZE[1] // 2 + SIZE[1], N // 2 - SIZE[0] // 2:N // 2 - SIZE[0] // 2 + SIZE[0]]


def read(x, y, window, pair):
    box = t.around(x, y)
    p = {f'shot {n}': t.look(s.plane(window, box, q), box) for n, q in enumerate(pair, 1)}
    p |= {'bare': t.look(t.bare(window, box), box), 'restored': t.look(t.restored(box), box), 'file': s.shown(box)}
    v = {n: np.float32(a[box_of]) / 257 for n, a in p.items()}
    return {n: float(np.median((a[..., 0] + a[..., 2]) / 2 - a[..., 1])) for n, a in v.items()}, {n: float(np.median(a.mean(-1))) for n, a in v.items()}


here, light = read(*t.PATCH, 'one', t.PAIR[1])
print('the patch: violet', {n: round(v, 1) for n, v in here.items()}, '| light', {n: round(v, 1) for n, v in light.items()}, flush=True)
some = [(name, *q) for name in s.windows for q in specks.in_order(name)]
got = []
for k in np.random.default_rng(509).permutation(len(some)):
    name, p, x, y = some[k]
    x, y = x + 20, y + 20
    g = lots.grounds[name]
    x0, y0 = g['corner']
    if g['busy'][y - y0, x - x0] < 60 or g['glint'][y - y0, x - x0] < 20 or not t.reaches(name, t.around(x + t.X, y + t.Y)) or np.hypot(x + t.X - t.PATCH[0], y + t.Y - t.PATCH[1]) < 60:
        continue
    v, dark = read(x + t.X, y + t.Y, name, [s.windows[name].numbers[q] for q in (p, p + 1)])
    if abs(dark['file'] / light['file'] - 1) > .2:
        continue
    got.append(v)
    if len(got) == 20:
        break
for n in here:
    a = sorted(v[n] for v in got)
    print(n, 'patch', round(here[n], 1), '| twenty calm places as dark: middle', round(float(np.median(a)), 1), 'highest', [round(q, 1) for q in a[-3:]], '|', 'over all' if here[n] > a[-1] else 'NOT over all', 'of', len(a), flush=True)
