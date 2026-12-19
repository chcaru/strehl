"""Review qf-restack: native crops and numbers from linear masters (float TIFF, BT.709, opened read only).

    python -I mcrop.py png <out.png> <T> <x> <y> <s> <z> <master.tiff> [...]   panels side by side
    python -I mcrop.py stats <x> <y> <w> <h> <master.tiff> [...]                 per-channel quantiles
    python -I mcrop.py npy <out.npy> <x> <y> <w> <h> <master.tiff>               a crop as float32

Display transforms as rv.py (qf-restack, restated): T1 identity to 0.8, then a soft knee to 1, sRGB, 8 bit;
T2 x16, T3 x1/4, T4 x4, T5 x1/16 before the same.
"""
import sys

import numpy as np
import tifffile

GAIN = {'T1': 1.0, 'T2': 16.0, 'T3': 0.25, 'T4': 4.0, 'T5': 1 / 16}


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def show(lin, t):
    x = lin * GAIN[t]
    x = np.where(x <= 0.8, x, 0.8 + 0.2 * (1 - np.exp(-(x - 0.8) / 0.8)))
    return (srgb(x) * 255 + 0.5).astype(np.uint8)


def region(p, x, y, w, h):
    m = tifffile.memmap(p, mode='r')
    return np.asarray(m[y:y + h, x:x + w]).astype(np.float32)


def main():
    cmd = sys.argv[1]
    if cmd == 'png':
        from PIL import Image
        out, t = sys.argv[2], sys.argv[3]
        x, y, s, z = (int(v) for v in sys.argv[4:8])
        parts = []
        for p in sys.argv[8:]:
            d = show(region(p, x, y, s, s), t)
            d = d.repeat(z, 0).repeat(z, 1)
            parts += [d, np.full((d.shape[0], 6, 3), 255, np.uint8)]
        Image.fromarray(np.concatenate(parts[:-1], axis=1)).save(out)
        print(out, t, 'origin', x, y, 'size', s, 'zoom', z)
    elif cmd == 'stats':
        x, y, w, h = (int(v) for v in sys.argv[2:6])
        for p in sys.argv[6:]:
            a = region(p, x, y, w, h)
            q = np.percentile(a.reshape(-1, 3), [1, 50, 99, 99.9], axis=0)
            print(p)
            for name, row in zip(('p1', 'p50', 'p99', 'p99.9'), q):
                print('  %-6s R %.4f G %.4f B %.4f' % (name, *row))
    elif cmd == 'npy':
        x, y, w, h = (int(v) for v in sys.argv[3:7])
        np.save(sys.argv[2], region(sys.argv[7], x, y, w, h))


if __name__ == '__main__':
    main()
