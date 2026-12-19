"""qf-pinned: where two renders differ, over the whole frame.

    python -I diffmap.py master <a.tiff> <b.tiff> <out prefix> [thr]  linear masters (float), any change or >= thr
    python -I diffmap.py export <a.npy> <b.npy> <out prefix>       decoded PQ codes, |difference| >= 4 codes
    python -I diffmap.py control

Writes <prefix>.txt (totals, the changed share, the changed pixels' components by size with bbox and the
largest change, the 256 px tiles holding changes) and <prefix>-map.png (the frame shrunk 8 x: white where any
pixel of the 8 x 8 block changed). The control plants changes in a copy and must find exactly them.
"""
import sys

import numpy as np
from scipy import ndimage as ndi


def changed(read_a, read_b, h, w, thr):
    mask = np.zeros((h, w), bool)
    peak = np.zeros((h, w), np.float32)
    for y0 in range(0, h, 512):
        a = read_a(y0, min(y0 + 512, h)).astype(np.float32)
        b = read_b(y0, min(y0 + 512, h)).astype(np.float32)
        d = np.abs(a - b).max(axis=2)
        mask[y0:y0 + d.shape[0]] = d >= thr if thr > 0 else d > 0
        peak[y0:y0 + d.shape[0]] = d
    return mask, peak


def report(mask, peak, prefix, unit):
    h, w = mask.shape
    lab, n = ndi.label(mask, structure=np.ones((3, 3), bool))
    rows = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        sub = lab[sl] == i
        rows.append((int(sub.sum()), sl[1].start, sl[0].start, sl[1].stop, sl[0].stop, float(peak[sl][sub].max())))
    rows.sort(key=lambda r: -r[0])
    tiles = []
    for ty in range(0, h, 256):
        for tx in range(0, w, 256):
            c = int(mask[ty:ty + 256, tx:tx + 256].sum())
            if c:
                tiles.append((c, tx, ty, float(peak[ty:ty + 256, tx:tx + 256].max())))
    tiles.sort(key=lambda t: -t[0])
    with open(prefix + '.txt', 'w') as f:
        f.write('# changed pixels %d of %d (%.5f %%), components %d, tiles with a change %d, unit %s\n' % (
            mask.sum(), mask.size, 100.0 * mask.sum() / mask.size, n, len(tiles), unit))
        f.write('# components: size x0 y0 x1 y1 largest_change\n')
        for r in rows[:200]:
            f.write('C\t%d\t%d\t%d\t%d\t%d\t%.4f\n' % r)
        f.write('# tiles (256 px): changed_px x y largest_change\n')
        for t in tiles[:200]:
            f.write('T\t%d\t%d\t%d\t%.4f\n' % t)
    small = mask[:h // 8 * 8, :w // 8 * 8].reshape(h // 8, 8, w // 8, 8).any(axis=(1, 3))
    from PIL import Image
    Image.fromarray((small * 255).astype(np.uint8)).save(prefix + '-map.png')
    print(prefix, 'changed', int(mask.sum()), 'of', mask.size, '(%.5f %%)' % (100.0 * mask.sum() / mask.size),
          'components', n, 'tiles', len(tiles), 'largest components', rows[:5])
    return mask


def main():
    cmd = sys.argv[1]
    if cmd == 'master':
        import tifffile
        a = tifffile.memmap(sys.argv[2], mode='r')
        b = tifffile.memmap(sys.argv[3], mode='r')
        assert a.shape == b.shape
        m, p = changed(lambda y0, y1: np.asarray(a[y0:y1]), lambda y0, y1: np.asarray(b[y0:y1]),
                       a.shape[0], a.shape[1], float(sys.argv[5]) if len(sys.argv) > 5 else 0)
        report(m, p, sys.argv[4], 'linear master, change >= %s' % (sys.argv[5] if len(sys.argv) > 5 else 'any'))
    elif cmd == 'export':
        a = np.load(sys.argv[2], mmap_mode='r')
        b = np.load(sys.argv[3], mmap_mode='r')
        assert a.shape == b.shape
        m, p = changed(lambda y0, y1: np.asarray(a[y0:y1]), lambda y0, y1: np.asarray(b[y0:y1]),
                       a.shape[0], a.shape[1], 4)
        report(m, p, sys.argv[4], 'PQ codes, |difference| >= 4')
    elif cmd == 'control':
        rng = np.random.default_rng(1)
        a = rng.integers(0, 1023, (1000, 1200, 3)).astype(np.uint16)
        b = a.copy()
        b[100:110, 200:205, 1] += 4          # 50 px changed by 4: found
        b[500, 600, 0] += 3                  # 1 px changed by 3: not found at 4 codes
        b[900:902, 1100:1103, 2] -= 9        # 6 px: found
        m, p = changed(lambda y0, y1: a[y0:y1], lambda y0, y1: b[y0:y1], 1000, 1200, 4)
        m = report(m, p, 'C:/strehl-scratch/impl/qf-pinned/tables/diffmap-control', 'control')
        ok = int(m.sum()) == 56 and m[105, 202] and not m[500, 600]
        print('CONTROL', 'PASS' if ok else 'FAIL', int(m.sum()))


if __name__ == '__main__':
    main()
