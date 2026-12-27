"""Do a render by main's program and the whole masters lie on each other? python -B pair.py       on the kept window scarab-3
Its folds by main's program against the whole masters of the same recipe, which an earlier program made; and how many values `on` leaves
as today, bit for bit: there a whole master with `on` must hold today's bits, and that is the check of the whole pair."""
from base import *
from numpy.lib.stride_tricks import sliding_window_view                         # noqa: F401

name = 'scarab-3'; w = arms.place(name, 256); x0, y0 = w.where(0, 0); c = np.s_[256:-256, 256:-256]
load = lambda f: np.load(OLD / 'out' / f'arm-{name}-{f}-rgb.npy', mmap_mode='r')
h, wd = load('f-today').shape[:2]


def shift(p, q):
    """The move of q against p in px, by least squares, over the lit px."""
    p, q = (np.sqrt(np.maximum(v[..., 1], 0)) for v in (p, q)); gy, gx = np.gradient((p + q) / 2); t = p - q
    A = np.array([[(gx * gx).sum(), (gx * gy).sum()], [(gx * gy).sum(), (gy * gy).sum()]], float); return np.linalg.solve(A, [(gx * t).sum(), (gy * t).sum()])


for arm, whole in (('f-today', 'today'), ('b-pits', 'cure')):
    a = np.array(load(arm)[c]); b = strip(MASTER[whole], y0, x0, h, wd)[c]; d = np.abs(a - b)
    print(f'{arm} on the window against the whole master `{whole}`: off by {np.median(d):.6f} at the middle, {np.quantile(d[::3, ::3], .99):.5f} at 99 %, {d.max():.3f} at most; '
          f'the same bits {np.mean(a == b):.1%}; moved by {shift(b, a).round(5)} px; control, the other master: {np.median(np.abs(a - strip(MASTER["cure" if whole == "today" else "today"], y0, x0, h, wd)[c])):.6f}')
b = strip(MASTER['cure'], y0, x0, h, wd)[c]; print('control, one px beside:', shift(b, np.roll(b, 1, 1)).round(3))
t = np.array(load('f-today')[c])
for f in ('b-one', 'b-pits', 'b-untied'):
    e = (np.array(load(f)[c]) == t).all(-1); print(f'{f}: {e.mean():.1%} of the px hold the bits of today')
