"""The named harms in figures, on the masters: size and light of a disc or patch in both arms beside the captured planes.

    python -B spots.py <tag> <default master> <rule master> <scan folder> <whole.py's npz> <x>,<y>,<half width> ...        light: crops only

Green in DN at half size. Over the window: the sum of light over the raws' sharp plane (`refc`, floor of the window taken off), the px over
half of the rule's peak in each arm, the peak (3 x 3 mean), and the range of light over ALL planes at the peak (`low`, `top`): light over the most any plane has is invented.
"""
import pathlib
import sys

import cv2
import numpy as np
import tifffile

tag, f0, f1, scan, npz = sys.argv[1:6]
A = np.load(npz)['A']
M = [tifffile.memmap(f, mode='r') for f in (f0, f1)]
S = {n: np.load(pathlib.Path(scan) / (n + '.npy'), mmap_mode='r') for n in ('refc', 'low', 'top')}
for q in sys.argv[6:]:
    x, y, w = (int(v) // 2 for v in q.split(','))
    s = np.s_[y - w:y + w, x - w:x + w]
    d, r = (cv2.blur(np.asarray(m[2 * (y - w):2 * (y + w), 2 * (x - w):2 * (x + w), :3]).astype(np.float32).reshape(2 * w, 2, 2 * w, 2, 3).mean((1, 3)) @ A, (3, 3)) * 15872 for m in M)
    raw = cv2.blur(np.array(S['refc'][1][s]), (3, 3)) * 15872
    lo, hi = (np.array(S[n][s]) * 15872 for n in ('low', 'top'))
    j = np.unravel_index(r.argmax(), r.shape)
    base = np.percentile(raw, 20)
    over = lambda v: (v > base + .5 * (r.max() - base)).sum() * 4  # noqa: E731
    print('%s %d,%d window %d: peak default %.0f, rule %.0f, raws sharp plane there %.0f, over all planes %.0f to %.0f DN | px over half the peak: default %d, rule %d, raws %d | mean light default %.1f, rule %.1f, raws %.1f DN' % (
        tag, 2 * x, 2 * y, 4 * w, d.max(), r.max(), raw[j], lo[j], hi[j], over(d), over(r), over(raw), d.mean(), r.mean(), raw.mean()))
