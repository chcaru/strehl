"""Each judge is given its own reference: the sharpest single shot of each place in the place of the mend. python -B own.py three | beetle. It must say "the same", or refuse in words.

What `fallen` says "fell and is real" of is asked once more: does the very shot that was laid in hold that light? Then the call speaks against its own witness."""
import collections
import sys
from base import COL, high, load, np, root
from bench import fallen, nearer, sharpest
which = sys.argv[1]
w, v, o, some = load(which)
(x0, y0), s = w.where(0, 0), sharpest(w, at=some, into=v)
print(which, s, flush=True)
if 'short' not in sys.argv:
    print('nearer, the shots against themselves:', nearer(s, s, some, shots=w).count)
    t = nearer(v, s, some, shots=w)
    print('nearer, merge to shots:', t.count, t.controls, t.blind, flush=True)
    t = nearer(s, v, some, shots=w)
    print('nearer, shots to merge:', t.count, t.controls, t.blind, flush=True)
f = fallen(v, s, shots=w)
print('fallen, merge to shots:', f.counts, flush=True)
hs, hv = high(root(s.light)), high(root(v))
own = np.full(w.shape, -1)
d_ = np.full(w.shape, np.inf)
for x, y, r, plane in s.places:
    i, j = np.ogrid[:w.shape[0], :w.shape[1]]
    d = np.hypot(i + y0 - y, j + x0 - x) - r
    m = (d < d_) & (d < 40)
    own[m], d_ = plane, np.minimum(d_, d)
real = [p for p in f.all if p.says == 'fell and is real']
off = np.array([abs(p.plane - own[p.y - y0, p.x - x0]) if own[p.y - y0, p.x - x0] >= 0 else -1 for p in real])
inside = np.array([d_[p.y - y0, p.x - x0] <= 0 for p in real])
print('of', len(real), 'called "fell and is real": the plane named lies within 2 of the shot that was laid in at', int(((off >= 0) & (off <= 2)).sum()), ', 3 to 9 away at',
      int(((off > 2) & (off < 10)).sum()), ', 10 and more at', int((off >= 10).sum()), '; inside r itself', int(inside.sum()))
print('kept of the height, by how far that plane is:', {k: np.round(np.percentile([p.after / p.before for p, d in zip(real, off) if a <= d < b] or [0], (10, 50, 90)), 2).tolist() for k, a, b in (('0-2', 0, 3), ('3-9', 3, 10), ('10+', 10, 999))})
print('their height before, steps of the root:', np.round(np.percentile([p.before for p in real], (10, 50, 90)), 2), 'colours', collections.Counter(p.colour for p in real))
bad = [p for p in f.all if p.says == 'added and is false']
print('false:', len(bad), [(p.x, p.y, p.colour, p.before, p.after, p.plane) for p in bad][:8])
# the author's exemption: the very shot has under a tenth of the drawing of the sharpest plane there, so it brings the blur of another depth. How many are left, and how do they look?
edge = [p for p in bad if own[max(p.y - y0 - 6, 0):p.y - y0 + 7, max(p.x - x0 - 6, 0):p.x - x0 + 7].min() != own[max(p.y - y0 - 6, 0):p.y - y0 + 7, max(p.x - x0 - 6, 0):p.x - x0 + 7].max()]
print('of these', len(edge), 'lie within 6 px of the seam of a shot, with another shot or with the merge: not asked further')
bad = [p for p in bad if p not in edge]
if bad:
    from bench.points import HALF, patch
    from bench.sharpest import bands
    times, hs_ = np.zeros((len(bad), len(w.numbers))), np.zeros((len(bad), len(w.numbers)))
    for k in range(len(w.numbers)):
        light, spread = w._both(k)
        for n, p in enumerate(bad):
            q = root(patch(light[..., COL.index(p.colour)], p.y - y0, p.x - x0))
            times[n, k] = bands(q, max(float(spread[p.y - y0, p.x - x0]), 0) / (4 * q[HALF, HALF] ** 2))[0][HALF, HALF]
            hs_[n, k] = high(q)[HALF - 1:HALF + 2, HALF - 1:HALF + 2].max()
    mine = [w.numbers.index(int(own[p.y - y0, p.x - x0])) for p in bad]
    share = np.array([times[n, k] / max(times[n].max(), 1e-6) for n, k in enumerate(mine)])
    beside = np.array([(hs_[n, max(k - 1, 0)] + hs_[n, min(k + 1, len(w.numbers) - 1)]) / 2 / max(hs_[n, k], 1e-6) for n, k in enumerate(mine)])
    print('of these', int((share < .1).sum()), 'are where that shot is out of focus;', int(((share >= .1) & (beside < .5)).sum()), 'more stand under half as high in the shots beside it, grain;',
          int(((share >= .1) & (beside >= .5)).sum()), 'are left, and there the call is wrong of its own reference:', [(p.x, p.y, p.colour, p.after, round(float(a), 2), round(float(b), 2)) for p, a, b in zip(bad, share, beside) if a >= .1 and b >= .5][:12])
