"""What would a cure give, and what would it cost? By hand on the placed planes: blue of the px on a filled row is written new from the nearest rows of the plane that are not (one px to one side, two to the
other), plainly, or led by green and red of the px itself as plain rows show it. The same done to rows that are NOT filled (same rest of six) says what the cure itself spoils, for there the reading is known.
And two cheats: blue made smooth across the rows everywhere, and green pulled down. Bars counted as rows.py does."""
from base import *
from cure_core import new, sides
ST = {}; ER = {}; LT = {}; X3 = {e: [np.zeros((2, 2)), np.zeros(2)] for e in (1, 2)}
def count(name, p, near, k):
    v = np.maximum(p @ M, 1); q = v[..., 1] / np.maximum(v[..., 2], 20); b = v[..., 2]; L, A, R = q[:, :-2], q[:, 1:-1], q[:, 2:]; lit = np.minimum(b[:, :-2], b[:, 2:]) > 1000; g = lit & (A > 1) & (L < 1) & (R < 1); s = A / np.maximum(np.maximum(L, R), .02); bl = lit & (np.minimum(L, R) / np.maximum(A, .02) >= 1.5)
    c = ST.setdefault(name, np.zeros((4, 4))); far = np.array([e == 2 and not np.any(k[max(i - 1, 0):i + 2] == 0) for i, e in enumerate(k)])
    for e, m in enumerate((k == 0, k == 1, k == 2, far)): m = (near & m)[1:-1]; c[e] += [lit[:, m].sum(), (g & (s >= 1.1))[:, m].sum(), (g & (s >= 1.5))[:, m].sum(), bl[:, m].sum()]
beta = None
for step in (0, 1):
    for n in range(step, len(NUM), 4 if step == 0 else 2):                     # first the lead of green and red is learned on plain rows of one half of the planes, then used
        p = plane(n if step == 0 else n - 1); row, _ = sensor(NUM[n if step == 0 else n - 1], True); near = abs(row - np.rint(row)) < .25; k = kind(row)
        if step == 0:
            i, s = sides(row, 1); a, b = i + s, i - 2 * s; f = lambda c: (2 * c[:, a] + c[:, b]) / 3; y = np.log((np.maximum(p[:, i, 2], 1) + 40) / (np.maximum(f(p[..., 2]), 1) + 40)); xs = [np.log((np.maximum(p[:, i, c], 1) + 40) / (np.maximum(f(p[..., c]), 1) + 40)) for c in (1, 0)]; m = p[:, i, 2] > 500; X = np.stack([x[m] for x in xs], 1).astype(float); w_ = 1 / (1 + (y[m] / .5) ** 2); X3[1][0] += (X * w_[:, None]).T @ X; X3[1][1] += (X * w_[:, None]).T @ y[m]; continue
        p = np.maximum(p, 0); count('as it is', p, near, k)
        for nm, bt in (('blue from the rows beside', None), ('the same, led by green and red', beta)):
            for want, tag in ((0, ''), (1, ' [placebo: done to rows not filled]')):
                i, s = sides(row, want); c = p.copy(); c[..., 2] = new(p, i, s, bt); count(nm + tag, c, near, k)
                if want == 1:
                    t, e = p[:, i, 2], c[:, i, 2]; near_ = near[i]; pk = (t > 1500) & (t > 1.25 * p[:, i - 2, 2]) & (t > 1.25 * p[:, i + 2, 2]); fl = (t > 1500) & (abs(t / np.maximum(p[:, i - 2, 2], 1) - 1) < .05) & (abs(t / np.maximum(p[:, i + 2, 2], 1) - 1) < .05)
                    for h, q in (('small light', pk), ('even light', fl)): ER.setdefault((nm, h), []).append((e / np.maximum(t, 1))[q & near_[None, :]])
                else:
                    t, e = p[:, i, 2], c[:, i, 2]; pk = (np.maximum(t, e) > 1500) & (np.maximum(t, e) > 1.25 * p[:, i - 2, 2]) & (np.maximum(t, e) > 1.25 * p[:, i + 2, 2]); LT.setdefault(nm, []).append((e / np.maximum(t, 1))[pk])
        c = p.copy(); c[:, 1:-1, 2] = (p[:, :-2, 2] + 2 * p[:, 1:-1, 2] + p[:, 2:, 2]) / 4; count('CHEAT: blue made smooth across all rows', c, near, k)
        c = p.copy(); lim = np.maximum(np.maximum(p[:, :-2, 1] / np.maximum(p[:, :-2, 2], 9), p[:, 2:, 1] / np.maximum(p[:, 2:, 2], 9)) * p[:, 1:-1, 2], 0); c[:, 1:-1, 1] = np.minimum(p[:, 1:-1, 1], np.maximum(lim * 1.1, .3 * p[:, 1:-1, 1])); count('CHEAT: green pulled down', c, near, k)
    if step == 0: beta = np.linalg.solve(*X3[1]); print('plain rows: what is left of blue goes with green %.2f, with red %.2f' % tuple(beta))
print('in a million lights: bars of half on filled, same rest, others, others not beside a filled row | by a tenth | too blue by half')
for nm, c in ST.items(): print(f'{nm:66}', *[' '.join('%7.1f' % v for v in 1e6 * c[:, j] / c[:, 0]) + ' |' for j in (2, 1, 3)])
print('what the cure writes over what was read, on rows that are NOT filled'); 
for (nm, h), v in ER.items(): v = np.concatenate(v); print(f'{nm:34} {h:12} {len(v):7} px: middle {np.median(v):.3f}, 5 % {np.percentile(v, 5):.2f}, 95 % {np.percentile(v, 95):.2f}')
for nm, v in LT.items(): v = np.concatenate(v); print(f'on the filled rows, small lights: {nm:34} {len(v)} px: written over read, middle {np.median(v):.3f}, 5 % {np.percentile(v, 5):.2f}, 95 % {np.percentile(v, 95):.2f}')
