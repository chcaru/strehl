"""Point 3: each control of `drawing` made to fail by an INPUT (a made window), not by a broken measure. What fires, is the figure withheld, what is said."""
from rev import *
import importlib.util, io, contextlib
spec = importlib.util.spec_from_file_location('t', TREE / 'scripts/test-bench-arms.py'); T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
import bench; S = T.S
col = T.colours; N = T.SIDE
def show(what, w, pics=None, **k):
    d = bench.drawing(w, pics or {'skin': col(w.skin)}, sizes=True, **k)
    for name in d.middle:
        leak = {q: (d.middle[name][q], d.together[name][q], d.with_rims[name][q]) for q in d.withheld if any(v is not None for v in (d.middle[name][q], d.together[name][q], d.with_rims[name][q]))}
        print(f'## {what} | {name} | cells {int(d.cells.sum())} | told', {q: tuple(round(z, 2) for z in (d.middle[name][q], d.together[name][q])) for q in S.SIZES if d.middle[name][q] is not None}, '| LEAK' if leak else '')
    for q, why in d.withheld.items(): print('     withheld', q, ':', why)
    for t in d.warnings: print('     WARNING', t)
    return d
R = T.rough
# 1 flat grain: a few cells with drawing barely over the noise
i, j = np.indices((N, N))
for seed in (1, 2, 3):
    show(f'faint coarse drawing, much noise, seed {seed}', T.Made(R(1.6, seed=seed, much=16), noise=1.), cell=20)
show('coarse waves, the finest size empty', T.Made(R(4., much=80), noise=1.))
# 2 the known blur: only very long waves, no noise
show('waves of 40 px, no noise', T.Made(200 + 90 * np.sin(2 * np.pi * i / 40) * np.sin(2 * np.pi * j / 40), noise=.02, soft=5), cell=40)
# 3 grain that reads as drawing / 5 own grain
show('noise four times what the window says', T.Made(R(1.2, much=50), noise=4.), cell=40)
show('one shot as the picture, noisy', (w := T.Made(R(2.2, much=60), noise=1.3)), {'one shot': w.planes[T.SHARP], 'skin': col(w.skin)})
# 4 drawn 1.1 as strongly
show('drawing of 20 px and more alone', T.Made(R(9., much=120), noise=.02, soft=6.), cell=40)
# cells: just under, just over 20
for side in (4, 5):
    flat = np.full((N, N), 200.); flat[:side * 40, :160] = R()[:side * 40, :160]; show(f'{side * 4} cells of drawing', T.Made(flat, noise=.5))
# a thread that is one px wide, sharp in one plane: finest detail that the shots hold
hair = np.full((N, N), 200.); hair[:, ::12] = 320; show('hairs of one px', T.Made(hair, noise=.5))
