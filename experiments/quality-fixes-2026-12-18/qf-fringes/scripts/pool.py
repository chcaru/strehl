"""qf-fringes: the raw planes of one capture pooled: each tile from the plane in which it is sharpest.
python -I pool.py <dir> <name> <kind>  -> <dir>/<name>-<kind>-pooled.npy, and what its counting tiles say."""
import sys, glob, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np, fr
d, n, k = sys.argv[1:4]; B = {}; F = glob.glob('%s/%s-[0-9]*-%s.npy' % (d, n, k))
for f in F:
    for r in np.load(f):
        q = (r[0], r[1])
        if q not in B or r[3] > B[q][3]: B[q] = r
t = np.array(list(B.values())); np.save('%s/%s-%s-pooled.npy' % (d, n, k), t); print(*fr.summary(t, '%s raw %s, %d planes' % (n, k, len(F)), 50), sep='\n')
