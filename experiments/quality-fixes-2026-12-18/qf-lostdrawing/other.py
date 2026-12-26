"""Question 5: lost squares where the merge shows as much fine structure as the sharp plane, but another drawing (a second surface, or a glint
taken from a shorter shot): share 0.8 or more. By eye 2672,2264 is one of them, and no drawing is lost there.   python -B other.py"""
from common import *
from folds import folder
for n in ('dragonfly', 'beetle', 'scarab'):
    z, m, l = (np.load(folder(n) / f) for f in ('squares.npz', 'arms.npz', 'least.npz'))
    real = z['real'] & z['inside']
    lost, bad = real & (m['today-slope'] < .5), real & (m['today-slope'] < .25)
    o = m['today-share'] >= .8
    p = lambda k: '%d (%.1f %%)' % (k.sum(), 100 * k.sum() / real.sum())
    print(n, 'real', real.sum(), '| lost', p(lost), 'of them another drawing', p(lost & o), 'flat', p(lost & ~o), '| badly', p(bad), 'of them another drawing', p(bad & o), 'flat', p(bad & ~o), '| flat by kind', {k: int((lost & ~o & (l['kind'] == k)).sum()) for k in 'ABCD'})
