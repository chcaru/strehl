"""Masters to half size, green in parts of the pin, for doubt.py.   python -B halve.py <out folder> <scan folder> <name>=<master.tiff> ...

The camera's green is a sum of the master's three colours, fitted on the first master against the captured planes on mid-tones (the haze review's way, whole.py). One master at a
time, under 1.5 GB."""
import pathlib
import sys

import cv2
import numpy as np
import tifffile

cv2.setNumThreads(4)
out, scan = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
PIN, A = 15872., None


def half(f):
    p = tifffile.TiffFile(f).pages[0]
    o = p.dataoffsets
    assert p.compression == 1 and all(b - a == c for a, b, c in zip(o, o[1:], p.databytecounts)), 'not one block'
    m = np.memmap(f, p.dtype.newbyteorder(p.parent.byteorder), 'r', o[0], p.shape)
    return np.concatenate([np.asarray(m[i:i + 64]).astype(np.float32).reshape(-1, 2, 4752, 2, 3).mean((1, 3)) for i in range(0, 6336, 64)])


for a in sys.argv[3:]:
    n, f = a.split('=')
    m = half(f)
    if A is None:
        r = cv2.GaussianBlur(np.array(np.load(scan / 'refc.npy', mmap_mode='r')[1], np.float32), (0, 0), 3)
        ok = (r > 60 / PIN) & (r < 3000 / PIN)
        X, y = np.stack([cv2.GaussianBlur(m[..., c], (0, 0), 3)[ok][::37] for c in range(3)], 1), r[ok][::37]
        A = np.linalg.lstsq(X, y, rcond=None)[0]
        for _ in range(8):
            q = X @ A / y
            k = np.abs(q / np.median(q) - 1) < .1
            A = np.linalg.lstsq(X[k] / y[k, None], np.ones(k.sum()), rcond=None)[0]
        print('green = master x', A.round(4).tolist(), 'over the raws, median', round(float(np.median(X @ A / y)), 4))
        A = A.astype(np.float32)
    np.save(out / (n + '.npy'), m @ A)
    print(n, flush=True)
