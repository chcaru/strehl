"""Likeness and share of the judge's shot at every pit, on the hard floor px (rules.md, 2). python -B figures.py -> data/figures.json"""
from common import *
import folds
fine = lambda a: blur(a, .8) - blur(a, 3)
def on(a, ref, h):
    f, g = fine(a)[h], fine(ref)[h]; f, g = f - f.mean(), g - g.mean(); return float((f * g).sum() / np.sqrt((f*f).sum() * (g*g).sum())), float((f * g).sum() / (g*g).sum())
rng = np.random.default_rng(9); out = []
for n in ('six', 'left', 'top'):
    w = folds.inner(n); O = D / n; cure, chosen = (np.load(O / f'{a}.npy', mmap_mode='r') for a in ('cure', 'chosen'))
    for p in folds.pits(n):
        s = f"{p['x']}-{p['y']}"; h = np.load(D / f'mask-{n}-{s}.npz')['hard']; G = lambda a: np.ascontiguousarray(a[..., 1], 'f4')
        q = {k: G(folds.cut(w, w.planes[p['judge'] + d], p)) for k, d in (('shot', 0), ('next', 1), ('off12', 12))}; ref = q['shot']
        A = {'chosen': G(folds.cut(w, chosen, p)), 'cure': G(folds.cut(w, cure, p))} | {a: G(np.load(O / f'{s}-{a}.npy')) for a in ('held', 'mine', 'placebo')}
        c = A['cure']; need = np.sqrt(max(fine(ref)[h].var() - fine(c)[h].var(), 0)); g = rng.standard_normal(c.shape).astype('f4'); A['grain'] = c + g * need / fine(g)[h].std()
        A['next'], A['off12'], A['shot'] = q['next'], q['off12'], ref; r = {a: on(v, ref, h) for a, v in A.items()}
        up = {a: (r[a][0] - r['cure'][0], r[a][1] - r['cure'][1]) for a in r}; mended = lambda a: up[a][0] >= .10 and up[a][1] >= .15
        r |= dict(window=n, x=p['x'], y=p['y'], range=p['range'], judge=p['judge'], middle=p['middle'], six=(p['x'], p['y']) in [tuple(map(int, k)) for k in __import__('rule').SIX],
                  mended=mended('held') and all(up['placebo'][i] < .5 * up['held'][i] for i in (0, 1)), worse=up['held'][0] <= -.05, fails={a: bool(mended(a)) for a in ('grain', 'off12', 'placebo')},
                  light={a: float(np.median(A[a][h])) for a in ('shot', 'chosen', 'cure', 'mine', 'placebo')})
        out.append(r)
        print(n, s, p['range'], 'J', p['judge'], ' '.join('%s %.2f/%.2f' % (a, *r[a]) for a in ('chosen', 'cure', 'held', 'mine', 'placebo', 'grain', 'off12', 'next')), 'MENDED' if r['mended'] else 'WORSE' if r['worse'] else '-', {a: v for a, v in r['fails'].items() if v} or '', 'light', {a: round(v) for a, v in r['light'].items()}, flush=True)
(D / 'figures.json').write_text(json.dumps(out, indent=1))
for name, some in (('six', [r for r in out if r['six']]), ('lot', [r for r in out if not r['six']])):
    if not some: continue
    print(name, len(some), 'mended', sum(r['mended'] for r in some), 'worse', sum(r['worse'] for r in some), 'false: ', {a: sum(r['fails'][a] for r in some) for a in ('grain', 'off12', 'placebo')},
          'middle', {a: tuple(round(float(np.median([r[a][i] for r in some])), 2) for i in (0, 1)) for a in ('chosen', 'cure', 'held', 'placebo', 'next')})
