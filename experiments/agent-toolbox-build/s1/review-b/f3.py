"""One fold a window under the haze rule and one of today's recipe is not needed (w.whole): keeps the winner at 32 px, its share, the light."""
import sys, pathlib, os, numpy as np, bench
from bench.render import held
H = pathlib.Path('G:/strehl-work/tb-review-s1b')
for win in sys.argv[1:]:
    out = H / 'run' / win / 'f3.npz'; out.parent.mkdir(parents=True, exist_ok=True)
    w = bench.Window(H / 'store' / win, H / 'bin/strehl-merged.exe', H / 'store'); w = w if win == 'dragonfly' else w.wide
    with held('one fold of the kept window %s' % win, 22 if win == 'dragonfly' else 12):
        a = bench.fold(w, {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}, on='processor', filled_by=w.build)
    np.savez(out, light=a.light, win=np.int16(a.winner[4]), share=np.float16(a.sure[4])); print(win, a.light.shape, w.sizes, flush=True); del a
