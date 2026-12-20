"""qf-review-depthwin: integer shift of one master against another over the veil's region (phase correlation).

    python -I regveil.py <reference master> <moving master> [x0 y0 size]

Prints dx, dy such that moving[y + dy, x + dx] matches reference[y, x], and the correlation peak.
"""
import sys

import numpy as np
import tifffile

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def crop(path, x0, y0, s):
    m = tifffile.memmap(path, mode='r')
    a = np.asarray(m[y0:y0 + s, x0:x0 + s, :3], dtype=np.float32) @ LUMA
    a = np.log1p(np.maximum(a, 0) * 50)
    a -= a.mean()
    w = np.hanning(s)[:, None] * np.hanning(s)[None, :]
    return a * w


def main():
    x0, y0, s = (int(v) for v in sys.argv[3:6]) if len(sys.argv) > 5 else (240, 3700, 1024)
    r = crop(sys.argv[1], x0, y0, s)
    m = crop(sys.argv[2], x0, y0, s)
    f = np.fft.fft2(m) * np.conj(np.fft.fft2(r))
    c = np.real(np.fft.ifft2(f / (np.abs(f) + 1e-9)))
    iy, ix = np.unravel_index(int(np.argmax(c)), c.shape)
    dy = iy if iy < s // 2 else iy - s
    dx = ix if ix < s // 2 else ix - s
    print('shift dx %+d dy %+d peak %.3f' % (dx, dy, float(c.max())))


main()
