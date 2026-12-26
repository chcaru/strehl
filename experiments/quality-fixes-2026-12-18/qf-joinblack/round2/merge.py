"""The engine's merge of a kept window in numpy (scripts/bench/replay.py), on a window's file as it lies: what each plane counts for at each size.
    python -B merge.py check <today|mend>       against the engine's own fold"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[4] / 'scripts'), str(HERE.parents[2] / 'reviews/qf-joinblack')]
import bench.replay                                                               # noqa: E402
R = sys.modules['bench.replay']

G = pathlib.Path('G:/strehl-work/qf-joinblack')
WINDOW = {'today': pathlib.Path('G:/strehl-work/qf-pitfit/judge/store/scarab'), 'mend': G / 'judge/store/scarab-long', 'two': G / 'judge/store/scarab-colour'}
FOLD = {'today': G / 'folds/scarab', 'mend': G / 'folds/scarab-long', 'two': G / 'folds/scarab-colour'}
RECIPE = {R.HAZE: 'relative-contrast'}
CORNER = 3584, 3916


class Kept:
    """What replay.Merge asks of a window. `rect`: x, y, w, h on the merge's grid, or everything; `change(q, planes)` may give other planes and variance."""

    def __init__(self, arm, change=None):
        self.folder = WINDOW[arm]
        self.about = json.loads((self.folder / 'window.json').read_text('utf-8'))
        self.frames, self.change = self.about['frames'], change
        _, _, self.w, self.h = self.about['rect']
        self.wide = self

    def _read(self, q):
        n = self.w * self.h
        out = np.empty((13, n), '<f4')
        with open(self.folder / 'planes.bin', 'rb') as f:
            for v, (at, listed, _) in zip(out, self.frames[q]['blocks']):
                f.seek(at)
                if listed > n:
                    v[:] = np.frombuffer(f.read(4 * n), '<f4')
                else:
                    b = f.read(2 * n + 8 * listed)
                    v[:] = np.frombuffer(b, '<u2', n)
                    v[np.frombuffer(b, '<u4', listed, 2 * n)] = np.frombuffer(b, '<f4', listed, 2 * n + 4 * listed)
        out = out.reshape(13, self.h, self.w)
        return out if self.change is None else self.change(q, out)


def light(m, levels=None):
    total = m.total(m.levels if levels is None else levels)
    return np.minimum(np.maximum(total, m.low), m.high)


def engine(arm):
    return np.fromfile(FOLD[arm] / 'light-card.f32', '<f4').reshape(12, *[json.loads((FOLD[arm] / 'fold.json').read_text())['size'][k] for k in (1, 0)])


def place(x, y, w=1002):
    """Upright px to row, column on the merge's grid."""
    return (x - CORNER[0]) // 2, (2 * w - 1 - (y - CORNER[1])) // 2


if __name__ == '__main__':
    from mine import guard
    guard(6)
    m = R.Merge(Kept(sys.argv[2]), RECIPE)
    d = abs(light(m) - engine(sys.argv[2]))
    print(sys.argv[2], 'against the engine\'s fold: 99 %% within %.4f DN, most %.3f; peak %.2f GB' % (np.percentile(d, 99), d.max(), guard.peak))
