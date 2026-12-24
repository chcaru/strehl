"""Native crops of one subject at named places: default, rule, rule with the floor, and what the camera caught.

    python -B crops.py <out png> <scan folder> <size px> <default> <rule> <floor> <name>:<x>,<y>[:<white>] ...

A file ending in .avif is a finished HDR export (PQ, Rec. 2020), shown in its colours; a .tiff is a linear master, shown in its own three colours.
Rows: default, rule, floor, sharpest captured plane (the scan's green, half-size samples doubled, no colour). One transform a column for the first three rows:
linear light over white, clipped, gamma 1/2.2; white is the 99.8th percentile of the default's and the floor's crops together unless given. The captured row has its own
white: the same share of its crop. Origins, sizes and whites go to <out png>.txt."""
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np
import tifffile

out, scan, size, *files = sys.argv[1:7]
places, S = sys.argv[7:], int(size)
m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
p = np.power(np.arange(1024) / 1023, 1 / m2)
LUT = (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
M2020 = np.array([[1.6605, -.5876, -.0728], [-.1246, 1.1329, -.0083], [-.0182, -.1006, 1.1187]], np.float32)      # to sRGB's primaries


def load(f):
    if f.endswith('.avif'):
        a = imagecodecs.avif_decode(pathlib.Path(f).read_bytes())
        return lambda s: np.maximum(LUT[a[s][..., :3]] @ M2020.T, 0)
    a = tifffile.memmap(f, mode='r')
    return lambda s: np.maximum(np.asarray(a[s][..., :3], np.float32), 0) * 15872


arms = [load(f) for f in files]
ref = np.load(pathlib.Path(scan) / 'refc.npy', mmap_mode='r')
ref = ref if ref.ndim == 2 else ref[1]
cols, note = [], ['rows: default %s | rule %s | floor %s | captured plane, green' % tuple(files)]
for q in places:
    name, xy, *w = q.split(':')
    x, y = (int(v) for v in xy.split(','))
    r, c = min(max(y - S // 2, 0), 6336 - S) // 2 * 2, min(max(x - S // 2, 0), 9504 - S) // 2 * 2
    s = np.s_[r:r + S, c:c + S]
    v = [f(s) for f in arms]
    white = float(w[0]) if w else max(float(np.percentile(np.stack([v[0], v[2]]), 99.8)), 1e-3)
    g = cv2.resize(np.asarray(ref[r // 2:(r + S) // 2, c // 2:(c + S) // 2], np.float32), (S, S), interpolation=cv2.INTER_NEAREST) * 15872
    gw = max(float(np.percentile(g, 99.8)), 1e-3)
    cell = [k / white for k in v] + [np.repeat(g[..., None] / gw, 3, 2)]
    cell = [np.pad((np.clip(k, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8), ((0, 4), (0, 4), (0, 0)), constant_values=255) for k in cell]
    cols.append(np.vstack(cell))
    note.append('%s: middle %d,%d, origin %d,%d, %d px, white %.3g (captured %.0f DN); mean of rows %s' % (name, x, y, c, r, S, white, gw, ', '.join('%.3g' % k.mean() for k in (*v, g))))
cv2.imwrite(out, np.hstack(cols)[..., ::-1])
pathlib.Path(out + '.txt').write_text('\n'.join(note) + '\n')
print('\n'.join(note))
