"""The states of the light at any square of the green scarab, for this lane. No program of its own: the others import it.

The closed lane qf-n7 has them already (walk.py, steps.py, lots.py). Its walk.py writes into its own scratch and asks
for its own launcher, so its text is taken with this lane's folder in the place of that one, as it takes setup.py.
Nothing of it is changed on the disk. x, y in the names below are px of the upright merge; the file's are 44 more and
181 less."""
import os
import pathlib
import sys
import types

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(float(os.environ.get('GUARD_GB', '2.5')))

if os.environ.get('BENCH_LANE') != 'qf-r3':
    sys.exit('start it by the launcher of the lane')
CLOSED = pathlib.Path('C:/strehl-scratch/impl/wt/qf-n7/experiments/quality-fixes-2026-12-18/qf-n7')
G = pathlib.Path('G:/strehl-work/qf-r3')
os.environ['WALK'] = 'walk'

text = (CLOSED / 'walk.py').read_text('utf-8')
for a, b in (("pathlib.Path('G:/strehl-work/qf-n7') / os.environ", "pathlib.Path('G:/strehl-work/qf-r3') / os.environ"),
             ("!= 'qf-n7':", "!= 'qf-r3':"), ("BENCH_LANE='qf-n7'", "BENCH_LANE='qf-r3'")):
    if text.count(a) != 1:
        sys.exit(f'walk.py is another: {a}')
    text = text.replace(a, b)
W = types.ModuleType('walk')
W.__file__ = str(CLOSED / 'walk.py')
sys.modules['walk'] = W
argv, sys.argv = sys.argv, ['states.py']
sys.path.insert(0, str(CLOSED))
exec(compile(text, W.__file__, 'exec'), W.__dict__)
import steps as s                                                               # noqa: E402
sys.argv = argv
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cv2                                                                      # noqa: E402
import numpy as np                                                              # noqa: E402

both, choose = s.both, s.choose
X, Y, BOX = both.X, both.Y, s.BOX
LOCAL = G / 'local'

# The six places of the sheets: number, x, y of the file, window, what the closed lane's hands called it
PLACES = {1: (4063, 4799, 'one'), 2: (4108, 4590, 'one'), 3: (2230, 2998, 'two'), 4: (2209, 3070, 'two'),
          5: (2317, 2384, 'two'), 6: (4396, 4188, 'one')}
PAIR = {1: (143, 144), 2: (141, 142), 3: (124, 125), 4: (124, 125), 5: (112, 113), 6: (130, 131)}
FOUR = [(3879, 5102), (3924, 5024), (2653, 1850), (4463, 4194)]                 # line 2.1
PATCH, CORNER = (4022, 4638), (2139, 3067)                                      # line 4.1


def around(x, y, n=100):
    """The box whose look is n px a side round x, y of the file: what `through`, `lights` and `shown` take."""
    return x - X - n // 2 + BOX, y - Y - n // 2 + BOX, n - 2 * BOX, n - 2 * BOX


def reaches(window, box, off=0):
    """Whether the bare merge reaches the square that the look reads round this box."""
    c, (base, (x0, y0)) = s.square(box), s.bases[window]
    return bool(c[0].start - y0 >= off and c[1].start - x0 >= off and c[0].stop - y0 <= base.shape[0] - off
                and c[1].stop - x0 <= base.shape[1] - off)


def bare(window, box):
    c, (base, (x0, y0)) = s.square(box), s.bases[window]
    return np.array(base[c[0].start - y0:c[0].stop - y0, c[1].start - x0:c[1].stop - x0], np.float32) @ s.matrix


def restored(box):
    return np.array(s.mix[s.square(box)], np.float32)


def look(v, box, quiet=True):
    """The light of the square through the finish's last row; quiet=False: without its blur at dark skin (line 1.4)."""
    return s.through(v, box, p=s.finals.A if quiet else s.finals.A | {'quiet': 0.})


def last(box, mends=True, shift=0):
    """The file made again in this square: the light under the look, the grid's work, the mends, the look, the discs."""
    c = s.square(box)
    v = s.lay(s.up[c], c, s.grid)
    v = s.lay(v, c, s.mends) if mends else v
    x, y, a, b = box
    whole = np.load(both.OUT / 'finished-both-5.npy', mmap_mode='c')            # written in memory alone
    at = np.s_[y + Y - BOX:y + Y + b + BOX, x - BOX:x + a + BOX]
    whole[at] = look(np.roll(v, shift, 1), box)
    # discs() takes the addresses of choose.py: px of the merge
    W.discs(whole, lambda q: abs(q[0] - x - a / 2) < a and abs(q[1] - y - b / 2) < b)
    return np.array(whole[at])
