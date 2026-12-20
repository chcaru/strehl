"""Whole-frame speckle detector for linear masters (float TIFF, RGB, opened read only), by strips.

A speckle pixel, in any of R, G, B: the channel over 1.5 times the median of its own 7 x 7 neighbourhood and
over 0.02 of white, and the pixel's luma under 2 (not inside a fused glint, where every texture point would
count). Counted per 64 px tile. The lane's green test (G over 1.3 times max(R, B)) is reported too.

    python -I wfspeckle.py map <out.npz> <master.tiff>          per-tile counts (all channels; green-only)
    python -I wfspeckle.py box <x> <y> <w> <h> <master.tiff> [...] counts per 10 000 px in a box
    python -I wfspeckle.py plant <master.tiff> <x> <y> <w> <h>     control: plant points into a box and count
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

T = 64
STRIP = 512
PAD = 4
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def detect(a):
    """a: [h, w, 3] float32 with PAD px of margin on every side; returns (any, green) masks without margin."""
    y = a @ LUMA
    anyc = np.zeros(a.shape[:2], bool)
    for c in range(3):
        v = a[..., c]
        med = ndi.median_filter(v, 7)
        anyc |= (v > 1.5 * med) & (v > 0.02)
    anyc &= y < 2.0
    g = a[..., 1]
    medg = ndi.median_filter(g, 7)
    green = (g > 1.5 * medg) & (g > 0.02) & (g > 1.3 * np.maximum(a[..., 0], a[..., 2]))
    return anyc[PAD:-PAD, PAD:-PAD], green[PAD:-PAD, PAD:-PAD]


def read(m, x, y, w, h):
    H, W = m.shape[:2]
    x0, y0, x1, y1 = max(x - PAD, 0), max(y - PAD, 0), min(x + w + PAD, W), min(y + h + PAD, H)
    a = np.asarray(m[y0:y1, x0:x1]).astype(np.float32)
    return np.pad(a, ((y0 - (y - PAD), (y + h + PAD) - y1), (x0 - (x - PAD), (x + w + PAD) - x1), (0, 0)),
                  mode='edge')


def cmd_map(out, path):
    m = tifffile.memmap(path, mode='r')
    H, W = m.shape[:2]
    ty, tx = H // T, W // T
    ca = np.zeros((ty, tx), np.int32)
    cg = np.zeros((ty, tx), np.int32)
    for y in range(0, ty * T, STRIP):
        h = min(STRIP, ty * T - y)
        a = read(m, 0, y, tx * T, h)
        sa, sg = detect(a)
        ca[y // T:(y + h) // T] = sa.reshape(h // T, T, tx, T).sum(axis=(1, 3))
        cg[y // T:(y + h) // T] = sg.reshape(h // T, T, tx, T).sum(axis=(1, 3))
    np.savez_compressed(out, any=ca, green=cg, tile=T)
    print(path, 'tiles', ca.shape, 'any total', int(ca.sum()), 'green total', int(cg.sum()))


def cmd_box(x, y, w, h, paths):
    for p in paths:
        m = tifffile.memmap(p, mode='r')
        sa, sg = detect(read(m, x, y, w, h))
        print('%s box (%d,%d %dx%d): any %.1f green %.1f per 10 000 px' % (p, x, y, w, h, 1e4 * sa.mean(),
                                                                           1e4 * sg.mean()))


def cmd_plant(path, x, y, w, h):
    m = tifffile.memmap(path, mode='r')
    a = read(m, x, y, w, h)
    sa0, sg0 = detect(a)
    rng = np.random.default_rng(7)
    n = 40
    ys = rng.integers(PAD + 4, PAD + h - 4, n)
    xs = rng.integers(PAD + 4, PAD + w - 4, n)
    b = a.copy()
    for yy, xx in zip(ys, xs):
        b[yy, xx, 1] = max(2.0 * float(np.median(a[yy - 3:yy + 4, xx - 3:xx + 4, 1])), 0.05)
    sa1, sg1 = detect(b)
    hit = sum(bool(sa1[yy - PAD, xx - PAD]) for yy, xx in zip(ys, xs))
    hitg = sum(bool(sg1[yy - PAD, xx - PAD]) for yy, xx in zip(ys, xs))
    print('%s box (%d,%d %dx%d): before any %d green %d; %d planted green points (2x the local median): '
          'found any %d green %d; after any %d green %d' % (path, x, y, w, h, sa0.sum(), sg0.sum(), n, hit, hitg,
                                                            sa1.sum(), sg1.sum()))


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'map':
        cmd_map(sys.argv[2], sys.argv[3])
    elif c == 'box':
        cmd_box(*(int(v) for v in sys.argv[2:6]), sys.argv[6:])
    elif c == 'plant':
        cmd_plant(sys.argv[2], *(int(v) for v in sys.argv[3:7]))
