"""python five_sheet.py out.jpg : the five places (and the right rim) at full size, each pixel drawn twice as large. Columns: C finished, mix mended, mix mended 2, the crossed master lifted. Rows marked 'x6' are lifted six times in every column."""
import sys, cv2, numpy as np
from lifted_fn import tile
from see import load, enc
from where import W
P = [('1 seam', 3160, 3610, 1), ('2 knee', 4480, 1815, 1), ('3 hem, left', 1905, 5150, 6), ('3 also right', 4290, 5130, 6), ('4 strip', 3067, 5950, 1), ('5 square', 3485, 3300, 3)]
F = [('C finished', 'c-finished'), ('mix mended', 'crossed-mix-mended'), ('mix mended 2', 'crossed-mix-mended-2')]; M = [load(W + 'out/%s.tiff' % f) for _, f in F]; X = np.load(W + 'm/crossed/up.npy', mmap_mode='r'); R = []; n = 200
for t, x, y, k in P:
    r = [tile(m, x, y, n, k) for m in M]; v = np.asarray(X[y + 604 - 100:y + 704, x:x + 200]).clip(0, None); g = .2 / max(np.median(v.max(-1)), 6 / 14848); v = v * g; v = v / (1 + v.max(-1, keepdims=True) * .4); r.append((enc(np.clip(v, 0, 1))[..., ::-1] * 255).astype(np.uint8)); o = []
    for q, c in zip(r, [f[0] for f in F] + ['witness: crossed master']):
        q = np.ascontiguousarray(q.repeat(2, 0).repeat(2, 1)); s = '%s | %d,%d%s' % (c, x, y, '' if k == 1 or 'witness' in c else ' x%d' % k)
        q = np.vstack([np.full((22, 400, 3), 24, np.uint8), q]); cv2.putText(q, (t + ' | ' if c == 'C finished' else '') + s, (4, 15), 0, .42, (235, 235, 235), 1, cv2.LINE_AA); o.append(np.pad(q, ((0, 6), (0, 6), (0, 0)), constant_values=24))
    R.append(np.hstack(o))
cv2.imwrite(sys.argv[1], np.vstack(R), [cv2.IMWRITE_JPEG_QUALITY, 90])
