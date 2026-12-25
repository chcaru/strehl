"""What the examples' test does not ask: did the call give what its page says? On the made stack, with the engine.
Run: python binds.py <scripts folder>     (BENCH_PROGRAM named). Ends with 1, and a line NO for each thing that is not so."""
import re
import sys
import numpy as np
sys.path.insert(0, sys.argv[1])
import bench
H = sys.modules['bench.help']
wrong = []


def hold(what, true, seen=''):
    wrong.extend([] if true else [what])
    print('  ' if true else 'NO', what, seen)


m = bench.made_stack()
w = bench.window(m.stack, at=m.places['pit'], size=200, store=m.store)
i, j = np.mgrid[:200, :200]
pit = np.hypot(i - 100, j - 100) < 7
a = bench.fold(w)
for name, light in (('fold(w).light', a.light), ('w.planes[3]', w.planes[3])):     # the mirror lies to the right of this pit
    bright = light[..., 1] > 1000
    left, right = int(bright[:, :100].sum()), int(bright[:, 100:].sum())
    hold(f'{name} stands as the beetle does', right > 3 * left, (left, right))
dark = [float(w.planes[k][..., 1][pit].mean()) for k in range(len(w.planes))]
hold('.numbers and m.sharp name the plane whose pit is darkest', w.numbers[int(np.argmin(dark))] == m.sharp['pit'],
     (w.numbers[int(np.argmin(dark))], m.sharp['pit']))
hold("without='clamp' changes the merge", abs(bench.fold(w, without='clamp').light - a.light).max() > 10)
haze = w.recipe | {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
hold('the haze switch changes the merge', abs(bench.fold(w, haze).light - a.light).max() > 10)
g = bench.window(m.stack, at=m.places['ground'], size=60, store=m.store)
ratio = float(g.planes[8][..., 1].var() / g.variance[8].mean())
hold('.variance is the noise of a flat ground, within a factor of three', 1 / 3 < ratio < 3, round(ratio, 2))
for name, it in (('window', w), ('fold', bench.fold(w, on='processor')), ('made_stack', m)):
    gone = [n for n in re.findall(r'(?<!\w)\.([a-z]\w*)', H.parts(name)['Gives']) if not hasattr(it, n)]
    hold(f'the page of {name} promises nothing that is not there', not gone, gone)
said = set(re.findall(r"'(\w+)': ", H.listed(H.parts('fold')['Arguments'])['without'][1]))
hold('the page of fold names the parts that fold can leave out', said == set(bench.STAGES), sorted(said ^ set(bench.STAGES)))
sys.exit(bool(wrong))
