"""Question 5: the two measures side by side, and the mechanism of each lost square. THE RULES, written and committed before the first run.

AT THE LEAST: the share of a square's greens where today's merge is exactly the least of all planes (the engine's fold against the planes).
WHAT LIES THERE, square by square: 'drawing' passes the test of real drawing in places.py. 'plain dark' has no plane with detail over 4 times
its noise, and under 60 DN in today's merge. 'plain, lit' the same from 60 DN on. 'not clear' has detail that fails the focus or the likeness test.
MECHANISM of a lost square, the first that fits:
  over the top   half or more of its greens are exactly the greatest of all planes;
  A  clamp       half or more are at the least, and the sum before the clamp holds half or more of the pattern: the drawing was there, on a light
                 that is too low;
  B  fine sizes  the sum has lost it too, and at 2 and 4 px planes within 8 of the sharp one win at under half of the samples;
  C  average     at 2 and 4 px planes are averaged and not chosen at over half;
  D  other       none of these.
    python -B least.py <subject>"""
import json
import places as P
from common import *
from folds import folder, slug

name = sys.argv[1]
f = folder(name)
z = np.load(f / 'squares.npz')
q = P.Squares(name)
OFF = 256
e, real = z['inside'], z['real'] & z['inside']


def full(a, fill=0):
    out = np.full((q.H, q.W), fill, 'f4')
    out[OFF:-OFF, OFF:-OFF] = a
    return out


def arm(what):
    return np.load(f / (slug(what) + '.npy'), mmap_mode='r')[..., 1]


today = arm('today')
share = q.cells(full(today == arm('low'))).mean(-1)
top = q.cells(full((today == arm('high')) & (today > arm('low')))).mean(-1)
light = np.median(q.cells(full(today)), -1)
kinds = {'drawing': real, 'plain dark': e & (z['top'] <= 4) & (light < 60), 'plain, lit': e & (z['top'] <= 4) & (light >= 60)}
kinds['not clear'] = e & ~real & (z['top'] > 4)
m = np.load(f / 'arms.npz')
lost, bad = real & (m['today-slope'] < .5), real & (m['today-slope'] < .25)
print('%s: at the least of all planes %.1f %% of the greens of the inner squares; at the greatest %.2f %%' % (name, 100 * share[e].mean(), 100 * top[e].mean()))
for k, v in kinds.items():
    print('   %-11s %4.1f %% of the squares, %4.1f %% of all px at the least; at the least there %.2f' % (k, 100 * v.sum() / e.sum(), 100 * share[v].sum() / share[e].sum(), share[v].mean() if v.any() else 0))
print('   of the drawing\'s px at the least, %.0f %% lie in lost squares' % (100 * share[lost].sum() / share[real].sum()))
print('   lost squares by the share at the least (squares, lost, badly lost): ' + ' | '.join('%.1f to %.1f: %d, %.0f %%, %.0f %%' % (a, b, k.sum(), 100 * lost[k].sum() / max(k.sum(), 1), 100 * bad[k].sum() / max(k.sum(), 1))
      for a, b in ((0, .1), (.1, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01)) for k in [real & (share >= a) & (share < b)]))
for t in (.5, .7, .9):
    k = real & (share >= t)
    print('   told lost by a share of %.1f and over: finds %.0f %% of the lost, and %.0f %% of what it names is lost' % (t, 100 * (k & lost).sum() / max(lost.sum(), 1), 100 * (k & lost).sum() / max(k.sum(), 1)))
x, y = share[real], m['today-slope'][real]
rank = lambda v: v.argsort().argsort().astype(float)
print('   rank correlation of the share with the slope over the real squares: %.2f' % np.corrcoef(rank(x), rank(y))[0, 1])

w = np.load(f / 'winner-today.npz')
best = np.array(q.w.numbers)[z['best']]
per = lambda a: a[(OFF // P.Z) * 0:].copy()


def near(k, how='winner'):
    """Per square: the share of samples of size k won by a plane within 8 of the sharp one; or how far planes were chosen."""
    a = w[how][k]
    big = full(np.repeat(np.repeat(a.astype('f4'), 2, 0), 2, 1), np.nan)
    c = q.cells(big)
    return (np.abs(c - best[..., None]) <= 8).mean(-1) if how == 'winner' else c.mean(-1)


n = [near(k) for k in range(8)]
fine_near, chosen = np.minimum(n[0], n[1]), np.minimum(near(0, 'chosen'), near(1, 'chosen'))
total = m['no-clamp-slope']
kind = np.full(lost.shape, 'D', object)
kind[chosen < .5] = 'C'
kind[(total < .5) & (fine_near < .5)] = 'B'
kind[(share >= .5) & (total >= .5)] = 'A'
kind[top >= .5] = 'over the top'
arms = [a for a in ('haze', 'haze from 1', 'pits', 'one exposure', 'per level', 'no lift', 'lift', 'haze, lift', 'bound', 'haze, bound') if slug(a) + '-share' in m.files]
back = {a: (m[slug(a) + '-share'] >= .8) & (m[slug(a) + '-like'] >= .8) for a in arms}
print('   mechanism of the %d lost squares, and the share of each that an arm brings back:' % lost.sum())
for k in ('A', 'B', 'C', 'D', 'over the top'):
    s = lost & (kind == k)
    if s.any():
        print('     %-12s %4d (%.0f %%)  won near the sharp plane at 2, 4, 8, 16, 32, 64 px: %s | back: %s' % (k, s.sum(), 100 * s.sum() / lost.sum(), ' '.join('%.2f' % n[j][s].mean() for j in range(6)), ', '.join('%s %.0f %%' % (a, 100 * back[a][s].mean()) for a in arms)))
print('     rest of the real squares: won near at 2 to 64 px: %s' % ' '.join('%.2f' % n[j][real & ~lost].mean() for j in range(6)))
np.savez(f / 'least.npz', share=share, kind=kind.astype('U12'), near=np.array(n), chosen=chosen)
print('   place            slope least kind  near at 2 4 8 16 32 64          back by')
for g in json.loads((f / 'places.json').read_text()):
    i, j = g['i'], g['j']
    s = m['today-slope'][i, j]
    print('   %4d,%4d %-5s %.2f  %.2f  %-12s %s   %s' % (g['x'], g['y'], g['pool'], s, share[i, j], kind[i, j] if s < .5 else 'not lost', ' '.join('%.2f' % n[k][i, j] for k in range(6)),
          ', '.join(a for a in arms if back[a][i, j]) if s < .5 else ''))
