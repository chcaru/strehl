"""Review, P3 eye control at a size the viewer shows unscaled: a 200 px native crop, today beside a plant.

  python p3pair.py <tag> <x> <y> <depth> <mode lane|patch>
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/review-screen/scripts')
import d3spec  # noqa: E402
from p3check import plant  # noqa: E402

tag, x, y, depth, mode = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
s = 200
a = np.asarray(d3spec.load(tag)[y:y + s, x:x + s])
p, _ = plant(a, x, y, depth, mode)
print(d3spec.panel(f'p3pair-{tag}-full-x{x}-y{y}-s{s}-{mode}{depth}', [a, p], ['today', f'{mode} {depth}']))
