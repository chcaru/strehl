"""Light of the bright places over the captured sharp plane, for any number of masters.

    python -B bright.py <scan folder> <whole.py's npz> <name>=<master> ... [@<x>,<y>,<half width> ...]         about 1 GB a master: under locked.py

Green at half size, both smoothed by 2 half px. Per class of the raws' light (parts of the pin): the median and the sum of light over the raws, and the px that hold
under half of it. Then the places: sum over the window's px that are over half the pin in the raws. Fooled by: a wrong plane in the reference beside a bright
thing, so the medians are the first thing to read; the arms share the reference, so the difference between arms stands.
"""
import pathlib
import sys

import cv2
import numpy as np
import tifffile

scan, npz = sys.argv[1:3]
A = np.load(npz)['A']
G = lambda a: cv2.GaussianBlur(a, (0, 0), 2)  # noqa: E731
R = G(np.array(np.load(pathlib.Path(scan) / 'refc.npy', mmap_mode='r')[1], np.float32))
arms = [q.split('=') for q in sys.argv[3:] if q[0] != '@']
L = {n: G(np.asarray(tifffile.memmap(f, mode='r')[..., :3]).reshape(3168, 2, 4752, 2, 3).mean((1, 3), dtype=np.float32) @ A) for n, f in arms}
for lo, hi in ((.02, .1), (.1, .5), (.5, 1), (1, 2), (2, 5), (5, 10), (10, 20), (20, 1e9)):
    k = (R >= lo) & (R < hi)
    if k.sum() > 40:
        print('raws %5g to %5g times the pin, %7d px: ' % (lo, min(hi, 999), k.sum()) + ' | '.join('%s median %.3f sum %.3f under half %.1f %%' % (n, np.median(v[k] / R[k]), v[k].sum() / R[k].sum(), 100 * (v[k] < .5 * R[k]).mean()) for n, v in L.items()))
for q in sys.argv[3:]:
    if q[0] == '@':
        x, y, w = (int(v) // 2 for v in q[1:].split(','))
        s = np.s_[y - w:y + w, x - w:x + w]
        k = R[s] > .5
        if k.any():
            print('place %d,%d, %d px over half the pin: ' % (2 * x, 2 * y, k.sum()) + ' | '.join('%s median %.3f sum %.3f' % (n, np.median(v[s][k] / R[s][k]), v[s][k].sum() / R[s][k].sum()) for n, v in L.items()))
