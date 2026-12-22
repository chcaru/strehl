"""Of the picture's outlined places in the default, how many an arm still has within 6 px: python armplaces.py base.json arm.json ..."""
import json, sys
import numpy as np
P = lambda f: np.array([(d['x'], d['y']) for d in json.load(open(f))['list']]).reshape(-1, 2)
b = P(sys.argv[1])
for f in sys.argv[2:]:
    a = P(f); n = sum((np.abs(a - p).max(1) <= 6).any() for p in b) if len(a) else 0
    print(f, 'outlined', len(a), '; of the %d places still' % len(b), n)
