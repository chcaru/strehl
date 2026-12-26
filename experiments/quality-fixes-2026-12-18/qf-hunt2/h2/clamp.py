"""h2: is the last clamp what writes the violet hairs? Per colour, camera values: the merge against the least of all planes at that px.

    python clamp.py        three hairs of the scarab's window; the control is the same count on the hair's own skin beside it
"""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hunt import mat                          # noqa: E402
import numpy as np                            # noqa: E402
import tifffile                               # noqa: E402
mat.guard()
s = 'scarab'
X, Y = mat.corner(s)
N = mat.energy(s).shape[0]
Mi = np.linalg.inv(np.array(mat.MATRIX[s], 'f8'))
C = 'G:/strehl-work/qf-c27/masters/green-scarab/ring-floor/master.tiff'


def at(p, x, y, n):
    a = tifffile.memmap(p, mode='r')
    q = np.rot90(np.array(a[x:x + n, a.shape[1] - y - n:a.shape[1] - y]), 1)
    return q.astype('f4') / (1 if q.dtype.kind == 'f' else 65535)


for name, x, y, n in (('hair 4984,5620', 4960, 5590, 60), ('hair 4990,5850', 4970, 5830, 60), ('beads 4990,5790', 4970, 5760, 60), ('ground 4900,5500', 4870, 5470, 60)):
    low, most = None, None
    for k in range(N):
        p = np.array(mat.plane(s, k)[y - Y:y - Y + n, x - X:x - X + n]).astype('f4')
        low = p if low is None else np.minimum(low, p)
    k = mat.sharp(s, x + n // 2, y + n // 2, 1)
    shot = np.array(mat.plane(s, k)[y - Y:y - Y + n, x - X:x - X + n]).astype('f4')
    today = np.array(mat.finished(s)[y - Y:y - Y + n, x - X:x - X + n]).astype('f8') @ Mi.T * mat.WHITE
    rf = at(C, x, y, n).astype('f8') @ Mi.T * mat.WHITE
    sh = shot @ np.array(mat.MATRIX[s], 'f4').T
    hue = today @ np.array(mat.MATRIX[s]).T
    v = (hue[..., 1] < .5 * np.minimum(hue[..., 0], hue[..., 2])) & (sh[..., 1] > 60)
    for w, t in (('violet px', v), ('the rest', ~v)):
        if t.sum() < 20:
            continue
        on = [float((np.abs(today - low)[..., c][t] < 1.5).mean().round(2)) for c in range(3)]
        print(name, 'plane', k, w, int(t.sum()), 'on the least plane, red green blue', on,
              'DN, middle: shot', np.median(shot[t], 0).round(0).tolist(), 'today', np.median(today[t], 0).round(0).tolist(), 'least', np.median(low[t], 0).round(0).tolist(), 'ring+floor', np.median(rf[t], 0).round(0).tolist(), flush=True)
