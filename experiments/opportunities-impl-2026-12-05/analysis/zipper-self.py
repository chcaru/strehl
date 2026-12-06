"""A two-photosite colour alternation an arm adds, against a reference render of the same capture.

  python zipper-self.py <reference/master.tiff> <arm/master.tiff> [...] [--block 8] [--top 6]
                        [--region x0 y0 x1 y1]

Every master carries a coherent period-2 component of its own (single frames read 3-10 % of level
beside edges on the A7CR rig), so each arm is read against a reference: per block and colour, the
SIGNED coherent amplitudes mean((-1)^x v) and mean((-1)^y v) are differenced between arm and
reference and divided by the reference block's level of that colour (floored at 0.05 of the
block's brightest colour); the block's index is its largest colour. Printed per arm: lit blocks
(level over 0.01), how many exceed 3 %, 6 % and 12 %, the 99.9th percentile, the worst blocks.

Known blind spot: on thin bright lines the line's own texture dominates the index, so read the
worst blocks with crops. Control: a planted 5 % alternation over a quarter of the reference reads
0.0500 there and 0.0000 elsewhere.
"""
import sys

import numpy as np
import tifffile


def coherent(m, B):
    H, W, _ = m.shape
    H, W = H - H % B, W - W % B
    m = m[:H, :W]
    sx = np.where(np.arange(W) % 2 == 0, 1.0, -1.0)[None, :, None]
    sy = np.where(np.arange(H) % 2 == 0, 1.0, -1.0)[:, None, None]
    blocks = lambda a: a.reshape(H // B, B, W // B, B, 3)
    return blocks(m * sx).mean((1, 3)), blocks(m * sy).mean((1, 3)), blocks(m).mean((1, 3))


def index(m, ref, B):
    ax, ay, _ = coherent(m, B)
    rx, ry, lv = coherent(ref, B)
    floor = 0.05 * lv.max(2, keepdims=True)
    d = np.maximum(np.abs(ax - rx), np.abs(ay - ry)) / np.maximum(np.maximum(lv, floor), 1e-3)
    return d.max(2), lv.max(2)


def main():
    paths = [a for a in sys.argv[1:] if a.endswith('.tiff')]
    arg = lambda k, d: int(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    B, top = arg('--block', 8), arg('--top', 6)
    region = None
    if '--region' in sys.argv:
        i = sys.argv.index('--region')
        region = [int(v) for v in sys.argv[i + 1:i + 5]]
    ref = np.asarray(tifffile.memmap(paths[0]), dtype=np.float32)
    for n, path in enumerate(paths[1:]):
        m = np.asarray(tifffile.memmap(path), dtype=np.float32)
        if region:
            x0, y0, x1, y1 = region
            m = m[y0:y1, x0:x1]
        if n == 0:
            plant = ref.copy()
            q = ref.shape[0] // 4
            plant[:q] *= 1 + 0.05 * np.where(np.arange(ref.shape[1]) % 2 == 0, 1.0, -1.0)[None, :, None]
            z, lv = index(plant, ref, B)
            lit = lv > 0.01
            print('control: planted 5 %%: median %.4f in the planted quarter, %.4f elsewhere'
                  % (float(np.median(z[:q // B][lit[:q // B]])), float(np.median(z[q // B + 1:][lit[q // B + 1:]]))))
            del plant
        z, lv = index(m, ref, B)
        lit = lv > 0.01
        zl = np.where(lit, z, 0)
        print('== %s: lit blocks %d; over 3 %% %d, 6 %% %d, 12 %% %d; p99.9 %.4f'
              % (path, int(lit.sum()), int((zl > 0.03).sum()), int((zl > 0.06).sum()), int((zl > 0.12).sum()),
                 float(np.percentile(z[lit], 99.9))))
        ox, oy = (region[0], region[1]) if region else (0, 0)
        for k in np.argsort(zl.ravel())[::-1][:top]:
            by, bx = divmod(int(k), zl.shape[1])
            print('   block x %5d y %5d: %.3f (level %.3f)' % (ox + bx * B, oy + by * B, zl[by, bx], lv[by, bx]))


main()
