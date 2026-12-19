"""Review qf-restack: local shift of b against a (decoded PQ arrays) on a grid of 512 px tiles, by phase
correlation of PQ luma with a parabolic sub-pixel peak. Tiles with little structure are skipped.

    python -I shift.py <a.npy> <b.npy> [dx dy]

Prints, per tile with structure, its centre and the shift (b = a moved by (sx, sy)), then the median.
Control: b = a rolled by (3, -2) reads (3, -2).
"""
import sys

import numpy as np

W = np.array([0.2627, 0.6780, 0.0593], np.float32)


def pc(a, b):
    fa, fb = np.fft.fft2(a), np.fft.fft2(b)
    r = fb * np.conj(fa)
    r /= np.abs(r) + 1e-9
    c = np.fft.ifft2(r).real
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    n = c.shape[0]

    def para(m, z, p):
        d = m - 2 * z + p
        return 0.0 if d == 0 else 0.5 * (m - p) / d

    sy = iy + para(c[(iy - 1) % n, ix], c[iy, ix], c[(iy + 1) % n, ix])
    sx = ix + para(c[iy, (ix - 1) % n], c[iy, ix], c[iy, (ix + 1) % n])
    sy = sy - n if sy > n / 2 else sy
    sx = sx - n if sx > n / 2 else sx
    return sx, sy, c.max()


def main():
    a = np.load(sys.argv[1], mmap_mode='r')
    b = np.load(sys.argv[2], mmap_mode='r')
    ox, oy = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 0)
    h, w = a.shape[:2]
    s = 512
    win = np.outer(np.hanning(s), np.hanning(s)).astype(np.float32)
    out = []
    for y in range(256, h - s - 256, 768):
        for x in range(256, w - s - 256, 768):
            ta = np.asarray(a[y:y + s, x:x + s]).astype(np.float32) @ W
            tb = np.asarray(b[y + oy:y + oy + s, x + ox:x + ox + s]).astype(np.float32) @ W
            if ta.std() < 20:
                continue
            sx, sy, peak = pc((ta - ta.mean()) * win, (tb - tb.mean()) * win)
            if peak < 0.05:
                continue
            out.append((x + s // 2, y + s // 2, sx + ox, sy + oy, peak))
            print('%5d %5d  %+7.2f %+7.2f  peak %.2f' % out[-1])
    if out:
        o = np.array(out)
        print('median shift %+.2f %+.2f over %d tiles' % (np.median(o[:, 2]), np.median(o[:, 3]), len(o)))


if __name__ == '__main__':
    main()
