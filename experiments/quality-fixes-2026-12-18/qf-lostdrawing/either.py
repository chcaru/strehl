"""Question 6: what the haze rule from size 1 brings back that two-reads does not, and the reverse.   python -B either.py"""
from common import *
from folds import folder
for n in ('dragonfly', 'beetle', 'scarab'):
    z, m = np.load(folder(n) / 'squares.npz'), np.load(folder(n) / 'arms.npz')
    real = z['real'] & z['inside']
    lost = real & (m['today-slope'] < .5)
    b = {a: (m[a + '-share'] >= .8) & (m[a + '-like'] >= .8) & lost for a in ('haze-from-1', 'pits', 'per-level', 'one-exposure', 'haze')}
    p, h = b['pits'], b['haze-from-1']
    print(n, 'lost', lost.sum(), '| back by two-reads', p.sum(), '| by haze from 1 only', (h & ~p).sum(), '| by either', (h | p).sum(), '| real squares not back by either %.1f %%' % (100 * (lost & ~h & ~p).sum() / real.sum()), '| per level only', (b['per-level'] & ~p & ~h).sum(), '| one exposure only', (b['one-exposure'] & ~p & ~h).sum())
