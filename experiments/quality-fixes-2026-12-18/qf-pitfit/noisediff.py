"""What moves when the range rule stands on the camera's noise model in place of 1.8 + 0.4 v: the engine's fold of the form against its own `hand-noise`. Whole windows.
    python -B noisediff.py <program's tag>"""
import json
import sys

import numpy as np
from pic import G, fold, mask

for w in ('scarab', 'beetle', 'dragonfly'):
    a, b = (f'{sys.argv[1]}-{w}-{arm}' for arm in ('pits', 'hand'))
    m, h, d = mask(a), mask(b), np.abs(fold(a) - fold(b))
    off = np.abs(m - h)
    told = json.load(open(G / 'folds' / a / 'fold.json'))['processor']['pits']
    print('%-9s mask: over 0.05 off at %.4f %% of the sites, at most %.3f; mean %.4f for %.4f by hand | light: over 1 DN off %.3f %% of the values, 99.9 %% within %.3f DN, farthest %.0f | the darkest and brightest planes with the model\'s noise, to 1 %%: %.1f %%, least %.3f of it'
          % (w, 100 * (off > .05).mean(), off.max(), m.mean(), h.mean(), 100 * (d > 1).mean(), np.quantile(d, .999), d.max(), 100 * told['noise_as_the_model'], told['noise_over_the_model_least']))
