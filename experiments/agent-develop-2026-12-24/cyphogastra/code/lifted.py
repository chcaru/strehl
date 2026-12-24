"""python lifted.py out.png SIZE ZOOM LIFT x,y+... name=file ... : crops.py with the shadows lifted LIFT times in linear light, the same for every column (for finding, not for judging)"""
import sys, cv2, numpy as np
from see import load, dec, enc
out, n, z, k = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); F = [a.split('=') for a in sys.argv[6:]]; M = [load(f) for _, f in F]; R = []
for p in sys.argv[5].split('+'):
    x, y = map(int, p.split(',')); r = []
    for (t, _), m in zip(F, M):
        v = dec(np.asarray(m[max(y - n // 2, 0):y + n // 2, max(x - n // 2, 0):x + n // 2]).astype(np.float32) / 65535) * k; v = v / (1 + v.max(-1, keepdims=True) * (1 - 1 / k)); a = np.ascontiguousarray((enc(np.clip(v, 0, 1))[..., ::-1] * 255).astype(np.uint8).repeat(z, 0).repeat(z, 1))
        cv2.putText(a, '%s %d,%d' % (t, x, y), (4, 14), 0, .45, (255, 255, 255), 1); r.append(np.pad(a, ((0, 6), (0, 6), (0, 0)), constant_values=60))
    R.append(np.hstack(r))
cv2.imwrite(out, np.vstack(R))
