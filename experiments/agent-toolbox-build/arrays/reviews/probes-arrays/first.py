"""The first result of a stranger: a scene of his own in numpy, a stack, the merge against the truth. python first.py SCRIPTS STORE"""
import sys
import time
begun = time.time()
import numpy as np
sys.path.insert(0, sys.argv[1])
from bench import *                                                     # noqa: E402,F403
lot = np.random.default_rng(3)
truth = np.kron(lot.uniform(.1, .3, (50, 75)), np.ones((8, 8)))[..., None] * np.ones(3)
fade = lambda k: 1 / (1 + abs(k - 6))
planes = [truth.mean() + (truth - truth.mean()) * fade(k) + lot.normal(0, .003, truth.shape) for k in range(12)]
w = stack_from(planes, white=1, noise=.003, what='squares of light that numpy drew', store=sys.argv[2])
for name, v in ('the merge', w.whole / w.about['white']), ('the average', np.mean(planes, 0)), ('the sharpest plane', planes[6]):
    print(f'{name}: {np.sqrt(np.mean((v - truth) ** 2)) / .003:.2f} times the noise of a plane off the truth')
print(f'{time.time() - begun:.0f} seconds from the start of Python')
