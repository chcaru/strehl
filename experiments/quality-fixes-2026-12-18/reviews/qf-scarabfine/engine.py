"""The kill test for "planes 5 to 40 away take part and wash the finest sizes out", by the ENGINE's own fold of chosen planes, not the numpy copy.
python -B engine.py <window> [centres]

For a sharp plane c, only cells whose pair starts within 1 of c are read. Arms, all the engine's:
  all       every plane
  only 4    c-4 .. c+5
  only 8    c-8 .. c+9
  no mid    every plane but those 5 to 40 away: if the cause is true this reads as 'only 4' does
  no near   every plane but those 2 to 4 away: reads as 'all' if the mid planes are the cause
  no far    every plane but those over 40 away: reads as 'all' if they do nothing
  sham mid  every plane but as many as 'no mid' leaves out, none of them 5 to 25 away: mostly far ones. It must read as 'all'
The two sharp planes are never left out. Folds are looks: another build filled the windows."""
from rv import *
name, many = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3
d = np.load(R / 'out' / f'pairs-{name}.npz')
g, w = Grid(name), inner(name, 256)
use = (d['best'] > .5) & (d['alike'] > .9) & (d['rim'] < .25)
pair, n = d['pair'], len(w.numbers)
count = np.array([(use & (np.abs(pair - c) <= 1)).sum() for c in range(n)])
centres = []
for c in np.argsort(-count, kind='stable'):
    if all(abs(c - o) >= 12 for o in centres) and 12 <= c < n - 13:
        centres.append(int(c))
    if len(centres) == many:
        break
print('##', name, 'centres', centres, 'cells', [int(count[c]) for c in centres], flush=True)
bend = J._steady(w)
A, B = spectra(d['p_a']), spectra(d['p_b'])
camera = None if w.about.get('noise') else 'ILCE-7CR:100'
got = {}


def one(planes):
    with render.held('review scarabfine ' + name, need=14):
        a = bench.fold(w, RECIPE[name], planes=planes, filled_by=w.build, camera=camera)
    return np.nan_to_num(bend(over(name, a.light[..., 1], w)))


full = one(None)
for c in centres:
    here = use & (np.abs(pair - c) <= 1)
    k = np.arange(n)
    away = np.where(k <= c, c - k, k - c - 1)                                   # from the pair c, c+1
    away = np.maximum(away, 0)
    mid = (away >= 5) & (away <= 40)
    far = np.flatnonzero(away > 25)
    sham = np.zeros(n, bool)
    sham[np.random.default_rng(3).permutation(far)[:mid.sum()]] = True
    arms = {'only 4': away <= 4, 'only 8': away <= 8, 'no mid': ~mid, 'no near': (away < 2) | (away > 4), 'no far': away <= 40, 'sham mid': ~sham}
    for arm, on in {'all': None, **arms}.items():
        p = full if on is None else one([w.numbers[q] for q in np.flatnonzero(on)])
        P = spectra(g.cut(p, np.flatnonzero(here)))
        m, t, r = strength(P, A[here], B[here], np.ones(here.sum(), bool))
        got.setdefault(arm, []).append((r, rings(P * (A[here] + B[here]).conj()) / 2, rings(A[here] * B[here].conj())))
        print(f'c {c} {arm:<9} {0 if on is None else int(n - on.sum()):>4} planes out  middle', ' '.join(f'{x:5.2f}' for x in m), ' | together', ' '.join(f'{x:5.2f}' for x in t), flush=True)
print('all centres')
for arm, v in got.items():
    r, mine, both = (np.concatenate([q[i] for q in v]) for i in range(3))
    print(f'{arm:<14} {len(r)} cells  middle', ' '.join(f'{x:5.2f}' for x in np.nanmedian(r, 0)), ' | together', ' '.join(f'{x:5.2f}' for x in mine.sum(0) / both.sum(0)), flush=True)
