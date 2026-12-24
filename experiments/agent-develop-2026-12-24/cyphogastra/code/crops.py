"""python crops.py out.jpg SIZE ZOOM x,y+x,y name=file.tiff ... : same place, same size, no transform; a row a place"""
import sys, cv2, numpy as np
from see import load
out, n, z = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); R = []; F = [a.split('=') for a in sys.argv[5:]]; M = [load(f) for _, f in F]
for p in sys.argv[4].split('+'):
    x, y = map(int, p.split(',')); r = []
    for (t, _), m in zip(F, M):
        x0, y0 = max(x - n // 2, 0), max(y - n // 2, 0); a = np.asarray(m[y0:y0 + n, x0:x0 + n]); a = ((a.astype(np.uint32) * 255 + 32767) // 65535).astype(np.uint8)[..., ::-1]
        a = a.repeat(z, 0).repeat(z, 1); a = np.pad(a, ((20, 0), (0, 6), (0, 0)), constant_values=60).copy(); cv2.putText(a, '%s  %d,%d' % (t, x, y), (4, 14), 0, .42, (255, 255, 255), 1); r.append(a)
    R.append(np.hstack(r))
cv2.imwrite(out, np.vstack(R), [1, 95])
