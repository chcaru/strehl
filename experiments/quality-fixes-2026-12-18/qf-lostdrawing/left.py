"""What no existing switch brings back: the lost squares by mechanism, and the places of the remainder.   python -B left.py <subject>"""
from common import *
from folds import folder, slug
name = sys.argv[1]
f = folder(name)
z, m, l = np.load(f / 'squares.npz'), np.load(f / 'arms.npz'), np.load(f / 'least.npz')
real = z['real'] & z['inside']
lost = real & (m['today-slope'] < .5)
is_back = lambda a: (m[slug(a) + '-share'] >= .8) & (m[slug(a) + '-like'] >= .8)
switches = [a for a in ('haze', 'haze from 1', 'pits', 'one exposure', 'per level') if slug(a) + '-share' in m.files]
any_ = np.any([is_back(a) for a in switches], 0)
print(name, 'lost', lost.sum(), '; back by', ', '.join('%s %d' % (a, (is_back(a) & lost).sum()) for a in switches), '; by any', (any_ & lost).sum())
rest = lost & ~any_
print('  the rest %d (%.1f %% of the real squares): ' % (rest.sum(), 100 * rest.sum() / real.sum()) + ', '.join('%s %d' % (k, (rest & (l['kind'] == k)).sum()) for k in ('A', 'B', 'C', 'D', 'over the top')))
half = rest & (m['pits-slope'] >= .5)
print('  of the rest, pits gives half or more but not 0.8: %d; pits shows as much structure as the plane, but another (share 0.8, likeness under 0.5): %d' % (half.sum(), (rest & (m['pits-share'] >= .8) & (m['pits-like'] < .5)).sum()))
flat = rest & (m['pits-share'] < .5)
print('  still flat with pits (share under 0.5): %d' % flat.sum())
for a in ('bound', 'haze, bound', 'patched today', 'patched pits'):
    if slug(a) + '-share' in m.files:
        print('     %-14s brings back %d of the rest, %d of the flat' % (a, (is_back(a) & rest).sum(), (is_back(a) & flat).sum()))
brightest = np.array([[z['light'][z['best'][i, j]][max(i - 3, 0):i + 4, max(j - 3, 0):j + 4].max() / max(z['light'][z['best'][i, j], i, j], 1) for j in range(lost.shape[1])] for i in range(lost.shape[0])])
print('  brightest square within 100 px over the square\'s own light, middle: rest %.0f, brought back %.0f, not lost %.0f' % tuple(np.median(brightest[k]) for k in (rest, lost & any_, real & ~lost)))
o = np.random.default_rng(2512).permutation(np.argwhere(flat))[:6]
print('  six of the flat by lot:', ' '.join('%d,%d,0' % (z['x'][i, j], z['y'][i, j]) for i, j in o))
o = np.random.default_rng(2512).permutation(np.argwhere(rest & ~flat))[:6]
print('  six of the other rest:', ' '.join('%d,%d,0' % (z['x'][i, j], z['y'][i, j]) for i, j in o))
