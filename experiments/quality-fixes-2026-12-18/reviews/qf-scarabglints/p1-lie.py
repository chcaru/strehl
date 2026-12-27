"""Point 1. My own folds of the cure and of `both` against the whole master and against his; then the line of `lie`, with inputs that must fail."""
from rv import *

q99 = lambda a, b: float(np.quantile(np.abs(a - b)[::3, ::3], .99))             # as `lie` has it
c = np.s_[256:-256, 256:-256]


def tell(label, a, b):
    d = np.abs(a - b)[c]; s = root(a[c]) - root(b[c])
    # my own estimator beside his: the worst 64 px tile by its mean, and the share of px that part by over .02 in the root of the light
    h, w = d.shape[0] // 64 * 64, d.shape[1] // 64 * 64
    tile = d[:h, :w].max(2).reshape(h // 64, 64, w // 64, 64).mean((1, 3))
    print(f'  {label:<44} 99 % {q99(a[c], b[c]):.6f}  most {d.max():.4f}  worst tile {tile.max():.5f}  px over .02 in the root {np.mean(np.abs(s).max(2) > .02):.4%}  same bits {np.mean(d == 0):.1%}', flush=True)


for name in NAMES:
    w = inner(name); x0, y0 = w.where(0, 0); h, wd = w.shape
    print('##', name, (x0, y0), (wd, h), flush=True)
    whole = cut(MASTER['cure'], y0, x0, h, wd); got = {}
    for arm, s in ARMS.items():
        a = fold(name, w, s); np.save(R / 'out' / f'merge-{arm}-{name}.npy', np.asarray(a.light, np.float32))
        got[arm] = finished(name, w, a); np.save(R / 'out' / f'fin-{arm}-{name}.npy', got[arm]); del a
    was = {k: np.load(HIS / f'{k}2-{name}.npy') for k in ('cure', 'both', 'on')}
    print('  my cure = his cure, every bit:', np.array_equal(got['cure'], was['cure']), '| my both = his both:', np.array_equal(got['both'], was['both']))
    tell('my cure against the cure\'s whole master', got['cure'], whole)
    tell('MUST FAIL today\'s whole master', got['cure'], cut(MASTER['today'], y0, x0, h, wd))
    tell('MUST FAIL the cure\'s master for `both`', got['both'], whole)
    tell('MUST FAIL `on` alone for `both`', got['both'], was['on'])
    tell('MUST FAIL `both` moved by 1 px', got['both'], np.roll(got['both'], 1, 1))
    tell('MUST FAIL `both` moved by a tenth of a px', got['both'], got['both'] * .9 + np.roll(got['both'], 1, 1) * .1)
    tell('`both` 1 % brighter', got['both'], got['both'] * 1.01)
    k = got['both'].copy(); k[600:900, 600:900] = whole[600:900, 600:900]
    tell('MUST FAIL a piece of 300 px of the cure in it', got['both'], k)
