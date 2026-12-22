"""Is an outlined glint's core turned neutral by the clip at the raw pin? python neutral.py COUNTS.json MASTER.tiff
Per outlined glint: interior pixels of its box whose three channels agree within 2 % (and are over 0.05), the rim's level
in the outline's channel. A core with 2 or more such pixels is called clipped. Control line: the same test on the
glints NOT outlined (local maxima over 8 x body), with a 5 px box, says how common a neutral core is anyway."""
import json, sys
import numpy as np, tifffile
from scipy import ndimage as ndi
from detect import body, R
L = json.load(open(sys.argv[1]))['list']
m = np.nan_to_num(tifffile.imread(sys.argv[2])[..., :3])
neu = (m.max(2) - m.min(2) < .02 * m.max(2)) & (m.max(2) > .05)
n = 0
for d in L:
    x, y, w, h = d['box']
    k = int(neu[y + 1:y + h - 1, x + 1:x + w - 1].sum())
    n += k >= 2
    if len(L) < 20:
        c = m[y:y + h, x:x + w, 'RGB'.index(d['channel'])]
        rim = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
        print(d['x'], d['y'], d['channel'], 'neutral px', k, 'rim max %.2f, core min %.2f' % (rim.max(), c[1:-1, 1:-1].min()))
p = m.max(2); b = np.maximum(body(m), .01)
c = (p == ndi.maximum_filter(p, 9)) & (p >= 8 * b)
s = ndi.uniform_filter(neu.astype(np.float32), 5) * 25
print(sys.argv[1], 'outlined', len(L), 'with a clipped neutral core', n, '| all glints', int(c.sum()), 'with 2+ neutral px in 5 x 5:', int((s[c] > 1.5).sum()))
