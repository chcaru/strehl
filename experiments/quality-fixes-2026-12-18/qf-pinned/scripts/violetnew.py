"""qf-pinned: violet pixels (green under 0.85 of red and of blue, largest channel >= lo of reference white) that one
export has and the other has not within 2 px, as components.

    python -I violetnew.py <a.npy> <b.npy> <out.txt> [lo 0.3]

Lists the components of "violet in b, not near violet in a" (new in b) and the reverse (gone in b), by size.
"""
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from rv import pq_to_rel, M2020_TO_709  # noqa: E402
from violet import violet_mask  # noqa: E402

a, b = (np.load(p, mmap_mode='r') for p in sys.argv[1:3])
lo = float(sys.argv[4]) if len(sys.argv) > 4 else 0.3
h, w = a.shape[:2]
ma = np.zeros((h, w), bool); mb = np.zeros((h, w), bool)
for y0 in range(0, h, 512):
    ma[y0:y0 + 512] = violet_mask(pq_to_rel(np.asarray(a[y0:y0 + 512])) @ M2020_TO_709.T, lo)
    mb[y0:y0 + 512] = violet_mask(pq_to_rel(np.asarray(b[y0:y0 + 512])) @ M2020_TO_709.T, lo)
st = np.ones((3, 3), bool)
near_a = ndi.binary_dilation(ma, st, iterations=2)
near_b = ndi.binary_dilation(mb, st, iterations=2)
out = []
for name, m, other in (('new in b', mb & ~near_a, None), ('gone in b', ma & ~near_b, None)):
    lab, n = ndi.label(m, st)
    rows = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        s = int((lab[sl] == i).sum())
        rows.append((s, sl[1].start, sl[0].start, sl[1].stop - sl[1].start, sl[0].stop - sl[0].start))
    rows.sort(key=lambda r: -r[0])
    out.append('# %s: %d px, %d components, %d of 9 px or more, %d of 25 or more' % (
        name, int(m.sum()), n, sum(r[0] >= 9 for r in rows), sum(r[0] >= 25 for r in rows)))
    out += ['%s\t%d\t%d\t%d\t%dx%d' % ((name,) + r) for r in rows[:25]]
out.insert(0, '# violet (G < 0.85 R and B), level >= %g of white; a=%s b=%s; totals a %d px, b %d px' % (
    lo, sys.argv[1], sys.argv[2], int(ma.sum()), int(mb.sum())))
open(sys.argv[3], 'w').write('\n'.join(out) + '\n')
print('\n'.join(out[:3] + [o for o in out if o.startswith('#')]))
