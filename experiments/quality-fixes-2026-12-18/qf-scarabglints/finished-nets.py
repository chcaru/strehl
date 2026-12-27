"""The net of 2 px on FINISHED light, by the reviewer's measure (nets.py, `held`): python -B finished-nets.py [a whole master.tiff]
A whole master keeps no merge, so its cut is taken back to the camera's colours in DN, and the windows' folds are asked in the same state. Without a master
it asks the folds alone: does the measure still tell `on` from `on` with `whole` there?  Squares over 1, 2, 4 % of the light, 32 px off the cut."""
from base import *
import mask as M
memguard.limit = lambda *a, **k: None                                           # the borrowed script sets a limit of its own; this lane's stands
sys.path.insert(0, str(HERE.parent / 'reviews/qf-glintnet'))
import held                                                                     # noqa: E402
sys.path[:] = [p for p in sys.path if 'wt\\qf-review' not in p]
held.R = G / 'out'; held.K = {n: common.WINDOWS[n][0] for n in ('scarab-1', 'scarab-2', 'scarab-3')}; held.opened = window


def ranges(name):
    r = held.ranges(name); f, w = window(name), arms.place(name, 256); (X, Y), (x0, y0) = f.where(0, 0), w.where(0, 0); h, wd = w.shape
    return {k: v[..., (y0 - Y) // 2:(y0 - Y + h) // 2, (x0 - X) // 2:(x0 - X + wd) // 2] for k, v in r.items()}


def count(a, r):
    e = held.mesh(a, r)[16:-16, 16:-16]; return [int((e > t).sum()) for t in (1, 2, 4)]


back = lambda f: f @ M.CAMERA * 14848


def at(name, file=None):
    """{what: counts} of one window."""
    r = ranges(name); w = arms.place(name, 256); x0, y0 = w.where(0, 0); get = lambda a: np.load(G / 'out' / f'{a}2-{name}.npy')
    out = {'merge, on': count(np.load(G / 'out' / f'merge-{name}-on.npy'), r), 'merge, whole': count(np.load(G / 'out' / f'merge-{name}-both.npy'), r), 'on': count(back(get('on')), r), 'whole': count(back(get('both')), r)}
    if file: out['master'] = count(back(strip(file, y0, x0, *w.shape)), r)
    return out


if __name__ == '__main__':
    a, m = np.load(G / 'out/both2-scarab-3.npy')[500:900, 500:900] @ M.CAMERA * 14848, np.load(G / 'out/merge-scarab-3-both.npy')[500:900, 500:900]; ok = (m > 50) & (m < 4000)
    print('back in the camera\'s colours, a finished px over its merge, middle:', *(f'{np.median((a / m)[..., c][ok[..., c]]):.3f}' for c in range(3)))
    for name in ('scarab-3', 'scarab-2', 'scarab-1'):
        print(name, at(name, *sys.argv[1:2]), flush=True)
