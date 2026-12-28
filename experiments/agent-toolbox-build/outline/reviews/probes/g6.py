from base import *
import re, os
src = open('g4.py').read().split("res = {}")[0].split('from base import *')[1]; exec(src)
for name, p in [('scarab-cure', G + 'qf-pitcard/whole/scarab-cure/master.tiff'), ('scarab-cure3', G + 'qf-pitcard/whole/scarab-cure3/master.tiff'), ('c27 unset', G + 'qf-c27/masters/green-scarab/unset/master.tiff'), ('c27 ring-floor', G + 'qf-c27/masters/green-scarab/ring-floor/master.tiff')]:
    if not os.path.exists(p): print(name, 'none'); continue
    a = up(p); q = np.asarray(a[::23, ::23], np.float32); SC = float(np.percentile(np.sqrt(np.maximum(q, 0)).mean(-1), 95)); r, t = run(a, 1, -44, 181); print(name, 'striped', len(r), 'of', t, flush=True)
