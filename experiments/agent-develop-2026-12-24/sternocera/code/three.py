"""One sheet of full-size crops. python three.py OUT.jpg NAME=file.tiff ..."""
import sys, cv2, numpy as np
from see import load
F = [a.split('=') for a in sys.argv[2:]]; F = [(n, load(f)) for n, f in F]; rows = []
for t, x, y in (('brightest mirror', 1880, 5320), ('wing-case skin', 1500, 7300), ('shield', 2600, 2950), ('leg', 700, 3380)):
    r = []
    for n, a in F:
        c = np.asarray(a[y - 300:y + 300, x - 300:x + 300]); c = c / 257. if c.dtype == np.uint16 else c
        c = np.pad((c[..., ::-1] + .5).astype(np.uint8), ((22, 4), (0, 4), (0, 0)), constant_values=60); cv2.putText(c, '%s: %s, %d,%d' % (n, t, x, y), (4, 15), 0, .5, (255, 255, 255), 1); r.append(c)
    rows.append(np.hstack(r))
cv2.imwrite(sys.argv[1], np.vstack(rows), [1, 92])
