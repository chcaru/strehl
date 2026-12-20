"""qf-review-depthwin: how far two linear masters differ, whole frame and in one box.

    python -I mdiff.py <a.tiff> <b.tiff> [x y w h]

Prints the share of pixels whose largest channel differs by more than 0.1 %, 1 % and 5 % of the larger value, the
largest absolute difference, and (with a box) the same inside the box.
"""
import sys

import numpy as np
import tifffile


def stats(a, b, label):
    a = a.astype(np.float32)
    b = b.astype(np.float32)
    d = np.abs(a - b).max(axis=2)
    ref = np.maximum(np.abs(a).max(axis=2), np.abs(b).max(axis=2))
    rel = d / np.maximum(ref, 1e-3)
    n = d.size
    print('%s: px %d; equal %.4f; rel > 0.1%% %.4f; > 1%% %.4f; > 5%% %.4f; max abs %.4g' % (
        label, n, float((d == 0).sum()) / n, float((rel > 1e-3).sum()) / n, float((rel > 1e-2).sum()) / n,
        float((rel > 5e-2).sum()) / n, float(d.max())))


def main():
    a = tifffile.memmap(sys.argv[1], mode='r')
    b = tifffile.memmap(sys.argv[2], mode='r')
    print(sys.argv[1], 'vs', sys.argv[2])
    if len(sys.argv) > 6:
        x, y, w, h = (int(v) for v in sys.argv[3:7])
        stats(np.asarray(a[y:y + h, x:x + w, :3]), np.asarray(b[y:y + h, x:x + w, :3]),
              'box (%d,%d %dx%d)' % (x, y, w, h))
    rows = a.shape[0]
    acc = None
    # whole frame in strips to bound memory
    tot = {'n': 0, 'eq': 0, 'r1': 0, 'r2': 0, 'r3': 0, 'mx': 0.0}
    for y0 in range(0, rows, 512):
        aa = np.asarray(a[y0:y0 + 512, :, :3], dtype=np.float32)
        bb = np.asarray(b[y0:y0 + 512, :, :3], dtype=np.float32)
        d = np.abs(aa - bb).max(axis=2)
        ref = np.maximum(np.abs(aa).max(axis=2), np.abs(bb).max(axis=2))
        rel = d / np.maximum(ref, 1e-3)
        tot['n'] += d.size
        tot['eq'] += int((d == 0).sum())
        tot['r1'] += int((rel > 1e-3).sum())
        tot['r2'] += int((rel > 1e-2).sum())
        tot['r3'] += int((rel > 5e-2).sum())
        tot['mx'] = max(tot['mx'], float(d.max()))
    n = tot['n']
    print('frame: px %d; equal %.4f; rel > 0.1%% %.4f; > 1%% %.4f; > 5%% %.4f; max abs %.4g' % (
        n, tot['eq'] / n, tot['r1'] / n, tot['r2'] / n, tot['r3'] / n, tot['mx']))


if __name__ == '__main__':
    main()
