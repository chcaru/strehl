"""The finished light against the finished judge's shot, in green, by part of the pit: floor (hard mask), rim, glint (over 4 times the floor's light in the shot). Detail of 2 to 8 px, weighed by nothing. Sharpening raises the share of every arm alike.
Likeness/share. Glints: at the root of the light, or one white px would be all."""
from common import *
import pictures
fine = lambda a: blur(a, .8) - blur(a, 3); A = ('chosen', 'cure', 'mine', 'disc', 'placebo'); T = {}
six = {f'{x}-{y}' for x, y in __import__('rule').SIX}; yy, xx = np.mgrid[-64:64, -64:64]; disc = np.hypot(yy, xx) <= 40
for p in pictures.ALL:
    s = f"{p['x']}-{p['y']}"; L = {a: np.sqrt(np.maximum(np.load(D / p['window'] / f'{s}-fin-{a}.npy')[16:-16, 16:-16, 1], 0).astype('f4')) for a in (*A, 'shot')}; h = np.load(D / f"mask-{p['window']}-{s}.npz")['hard']
    d = np.median(L['shot'][h]); gl = disc & (L['shot'] >= 2 * d); out = {}
    for k, q in (('floor', h), ('rim', disc & ~h & ~gl), ('glint', gl)):
        if q.sum() < 40: continue
        r = fine(L['shot'])[q]; r = r - r.mean()
        for a in A: v = fine(L[a])[q]; v = v - v.mean(); out[k, a] = ((v * r).sum() / np.sqrt((v*v).sum() * (r*r).sum()), (v * r).sum() / (r*r).sum()); T.setdefault(('six' if s in six else 'lot', k, a), []).append(out[k, a])
    print(p['window'], s, ' | '.join(k + ' ' + ' '.join('%s %.2f/%.2f' % (a, *out[k, a]) for a in A) for k in ('floor', 'rim', 'glint') if (k, 'cure') in out))
for g in ('six', 'lot'):
    for k in ('floor', 'rim', 'glint'): print(g, k, len(T[g, k, 'cure']), {a: '%.2f/%.2f' % tuple(np.median(T[g, k, a], 0)) for a in A}, 'likeness up by .05 or more over the cure, mine and disc:', *[sum(m[0] - c[0] >= .05 for m, c in zip(T[g, k, a], T[g, k, 'cure'])) for a in ('mine', 'disc')], 'down:', *[sum(m[0] - c[0] <= -.05 for m, c in zip(T[g, k, a], T[g, k, 'cure'])) for a in ('mine', 'disc')])
