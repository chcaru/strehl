"""python sheet.py out.jpg file.tiff size zoom cols x,y+x,y... : a contact sheet, numbered"""
import sys, cv2, numpy as np
from see import load
out, f, n, z, c = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); m = load(f); r = []
for i, p in enumerate(sys.argv[6].split('+')):
    x, y = map(int, p.split(',')); x0 = min(max(x - n // 2, 0), m.shape[1] - n); y0 = min(max(y - n // 2, 0), m.shape[0] - n)
    a = np.asarray(m[y0:y0 + n, x0:x0 + n]).astype(np.float32) / np.iinfo(m.dtype).max
    a = a.repeat(z, 0).repeat(z, 1).copy(); cv2.putText(a, '%d %d,%d' % (i, x, y), (4, 14), 0, .45, (1, 1, 0), 1)
    r.append(np.pad(a, ((0, 4), (0, 4), (0, 0)), constant_values=.4))
while len(r) % c: r.append(np.zeros_like(r[0]))
o = np.vstack([np.hstack(r[i:i + c]) for i in range(0, len(r), c)])
cv2.imwrite(out, (o[..., ::-1] * 255 + .5).astype(np.uint8), [1, 92])
