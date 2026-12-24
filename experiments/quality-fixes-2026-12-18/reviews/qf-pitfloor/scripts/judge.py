"""Take the measure apart, on every judged cell of a window and for every arm.    python -B judge.py <window>      (after least.py; light)

The reference of a cell is the pair of neighbouring planes with the most common grain (least.py: chosen from the planes alone, never from a fold).
  kept    cov(X, A) / cov(A, B) in the fine band (0.8 less 3 px, over the 3 px mean), mean of A and B as reference
  alike   the same over sqrt(var(X) cov(A, B))
  DN      kept without the division by the local light: the grain in DN. A veil lowers kept and leaves DN; a darkened floor does the reverse
  mid     kept in the band 2 less 6 px
Placebos and known inputs, made from the capture alone: noise = A's 3 px mean times a random field of the grain's own strength and blur; plane + 2, + 4, + 8; blur 1 px; sharpened; elsewhere = the fold of the
cell 48 px to the side; least9 = least of the planes within 4 of the pair (perfect depth); mean9 the same, mean; least of all.
Arms of the lane's replay are read from its own files; the engine's folds from the windows."""
import sys
import numpy as np
from scipy.ndimage import gaussian_filter
import own

name = sys.argv[1]
TAG = {'cy/w0': 'cyA', 'cy/w1': 'cyB', 'be/w0': 'beP', 'beF': 'beF'}[name]
W, C = own.opened(name), 48
z = np.load(own.OUT + 'out/least-%s.npz' % name.replace('/', '-'))
pair, rr, light, least = z['cell_pair'].astype(int), z['cell_r'], z['cell_light'], z['cell_least'][1]
R, K = pair.shape
big = lambda a: np.kron(a, np.ones((C, C), a.dtype))      # noqa: E731
Pm = np.full((W.h, W.w), -99)
Pm[:R * C, :K * C] = big(pair)
f32 = np.float32
FN = {'fine': lambda v: own.dog(v).astype(f32), 'DN': lambda v: own.dog(v, rel=False).astype(f32), 'mid': lambda v: own.dog(v, 2, 6).astype(f32)}
ref = {(b, s): np.zeros(Pm.shape, f32) for b in FN for s in 'AB'}
made = {k: np.zeros(Pm.shape, f32) for k in ('A', 'B', 'plane + 2', 'plane + 4', 'plane + 8', 'mean9')}
near = np.full(Pm.shape, 1e9, f32)
filt = {k: {b: np.zeros(Pm.shape, f32) for b in FN} for k in ('blur 1 px', 'sharpened', 'plane + 2', 'plane + 4', 'plane + 8')}
for j in range(W.n):
    d = j - Pm
    if not ((d >= -4) & (d <= 9)).any():
        continue
    g = own.pic(W.plane(j))
    F = {b: f(g) for b, f in FN.items()}
    for s, o in (('A', 0), ('B', 1)):
        m = d == o
        made[s][m] = g[m]
        for b in FN:
            ref[b, s][m] = F[b][m]
    for k, o in (('plane + 2', 2), ('plane + 4', 4), ('plane + 8', 8)):
        m = d == o
        for b in FN:
            filt[k][b][m] = F[b][m]
    m = d == 1
    if m.any():
        for k, v in (('blur 1 px', gaussian_filter(g, 1)), ('sharpened', 2 * g - gaussian_filter(g, 1))):
            for b, f in FN.items():
                filt[k][b][m] = f(v)[m]
    m = (d >= -4) & (d <= 5)
    near[m] = np.minimum(near[m], g[m])
    made['mean9'][m] += g[m] / 10
cell = lambda a: a[:R * C, :K * C].reshape(R, C, K, C).mean((1, 3), dtype=np.float64)      # noqa: E731
cov = lambda a, b: cell(a * b) - cell(a) * cell(b)      # noqa: E731
c = {b: cov(ref[b, 'A'], ref[b, 'B']) for b in FN}
var = cov(ref['fine', 'A'], ref['fine', 'A'])
rng = np.random.default_rng(5)
n = gaussian_filter(rng.standard_normal(Pm.shape), .7)
noise = gaussian_filter(made['A'], 3) * (1 + n / own.dog(1 + .01 * n).std() * .01 * np.sqrt(np.kron(np.pad(var, ((0, 1), (0, 1)), 'edge'), np.ones((C, C)))[:W.h, :W.w]))
A = {'noise': noise, 'elsewhere': np.roll(own.pic(W.fold), C, 1), 'mean9': made['mean9'], 'least9': near, 'least of all': z['lo'][1], 'engine today': own.pic(W.fold)}
if name == 'cy/w0':
    A['engine haze'] = own.pic(own.Win('cyR/w0').fold)
L = np.load('G:/strehl-work/qf-pitfloor/stage/cells-%s.npz' % TAG)
A |= {'replay ' + k: L[k] for k in L}
S = {}


def score(b, X):
    k = (cov(X, ref[b, 'A']) + cov(X, ref[b, 'B'])) / 2 / c[b]
    return k, k * np.sqrt(c[b] / np.maximum(cov(X, X), 1e-20))


for k in list(filt) + list(A):
    for b in FN:
        S[k, b] = score(b, filt[k][b] if k in filt else FN[b](A[k]))
np.savez(own.OUT + 'out/judge-%s.npz' % name.replace('/', '-'), pair=pair, r=rr, light=light, least=least, near=near, **{'A': made['A'], 'B': made['B']}, **{'%s|%s' % q: np.stack(v) for q, v in S.items()})
ok = (rr >= .5) & (light > 5) & (pair > 1) & (pair < W.n - 3)
ok[0], ok[-1], ok[:, 0], ok[:, -1] = [False] * 4
T = S['engine today', 'fine']
sets = {'all': ok, 'lost (kept today under 0.7)': ok & (T[0] < .7), 'half or more at the least': ok & (least >= .5)}
for t, m in sets.items():
    print('%s | %s, %d cells: median kept, alike, DN, mid | cells alike better / worse than the engine today by over 0.05 | kept better / worse by over 0.1' % (name, t, m.sum()))
    for k in list(filt) + list(A):
        a, d = S[k, 'fine'], S[k, 'fine'][1] - T[1]
        e = S[k, 'fine'][0] - T[0]
        print('   %-26s %5.2f %5.2f %5.2f %5.2f | %4d %4d | %4d %4d' % (k, np.median(a[0][m]), np.median(a[1][m]), np.median(S[k, 'DN'][0][m]), np.median(S[k, 'mid'][0][m]), (d[m] > .05).sum(), (d[m] < -.05).sum(), (e[m] > .1).sum(), (e[m] < -.1).sum()))
