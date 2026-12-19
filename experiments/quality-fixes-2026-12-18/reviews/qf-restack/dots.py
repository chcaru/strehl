"""Review qf-restack: isolated coloured dots (one to a few pixels whose hue its neighbourhood does not have).

    python -I dots.py <in.npy> <out.txt> [--plant]

On PQ codes (10 bit): per pixel the chroma vector c = (R - Y, B - Y) with Y the PQ luma; m = the 5 x 5 median of
each chroma component. A pixel is a dot when |c - m| (largest component) > 90 codes and the pixel's luma is at
least 60 codes (above the ground). Dot pixels joined by 8-connectivity make a dot; a dot of more than 25 pixels
is a coloured region, not a dot, and is not counted. Prints the count of dots and their pixels, and writes every
dot's centre, size and mean colour excess (R - Y, B - Y minus the median) to out.txt, largest excess first.

--plant puts ten 2 x 2 red dots and ten 2 x 2 green dots into a copy of the input at smooth lit places
(the control: all twenty must be found; the input's own count is printed first for comparison).
"""
import sys

import numpy as np
from scipy import ndimage as ndi

K = np.array([0.2627, 0.6780, 0.0593], np.float32)
THR, MIN_Y, MAX_PX = 90.0, 60.0, 25


def find(a, rows=512):
    h = a.shape[0]
    found = []
    for y0 in range(0, h, rows):
        ya, yb = max(0, y0 - 4), min(h, y0 + rows + 4)
        p = np.asarray(a[ya:yb]).astype(np.float32)
        y = p @ K
        c = np.stack([p[..., 0] - y, p[..., 2] - y], -1)
        m = np.stack([ndi.median_filter(c[..., i], 5) for i in range(2)], -1)
        e = c - m
        mask = (np.abs(e).max(-1) > THR) & (y >= MIN_Y)
        mask[: y0 - ya] = False
        mask[y0 - ya + rows:] = False
        lab, n = ndi.label(mask, structure=np.ones((3, 3)))
        if n == 0:
            continue
        idx = np.arange(1, n + 1)
        size = ndi.sum(mask, lab, idx)
        cy, cx = np.array(ndi.center_of_mass(mask, lab, idx)).T
        er = ndi.mean(e[..., 0], lab, idx)
        eb = ndi.mean(e[..., 1], lab, idx)
        for s, yy, xx, r, b in zip(size, cy, cx, er, eb):
            if s <= MAX_PX:
                found.append((int(round(xx)), int(round(yy + ya)), int(s), float(r), float(b)))
    return found


def report(found, out, label):
    found.sort(key=lambda f: -max(abs(f[3]), abs(f[4])))
    red = sum(1 for f in found if f[3] > THR / 2 and f[3] > abs(f[4]))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('# %s: dots %d, pixels %d, of them red-led %d\n# x y pixels dR dB\n' % (
            label, len(found), sum(f[2] for f in found), red))
        for f in found:
            fh.write('%d %d %d %+.0f %+.0f\n' % f)
    print(label, 'dots', len(found), 'pixels', sum(f[2] for f in found), 'red-led', red)


def main():
    a = np.load(sys.argv[1], mmap_mode='r')
    if '--plant' in sys.argv:
        h, w = a.shape[:2]
        y0, y1 = h // 2 - 512, h // 2 + 512
        p = np.asarray(a[y0:y1]).astype(np.float32)
        report(find(p, 256), sys.argv[2] + '.before', 'control strip before planting')
        lum = p @ K
        flat = (ndi.uniform_filter(lum, 9) > 200) & (ndi.generic_filter(lum, np.ptp, 9, mode='nearest') < 40) \
            if False else None
        g = ndi.gaussian_filter(lum, 3)
        sm = np.abs(lum - g)
        ok = (g > 150) & (ndi.maximum_filter(sm, 9) < 15)
        ys, xs = np.nonzero(ok[8:-8, 8:-8])
        rng = np.random.default_rng(5)
        pick = rng.choice(len(ys), 20, replace=False)
        planted = []
        for k, i in enumerate(pick):
            yy, xx = ys[i] + 8, xs[i] + 8
            if k < 10:
                p[yy:yy + 2, xx:xx + 2, 0] = np.minimum(1023, p[yy:yy + 2, xx:xx + 2, 0] + 200)
            else:
                p[yy:yy + 2, xx:xx + 2, 1] = np.minimum(1023, p[yy:yy + 2, xx:xx + 2, 1] + 200)
            planted.append((xx, yy + y0))
        found = find(p, 256)
        hits = sum(1 for (px, py) in planted if any(abs(f[0] - px) <= 2 and abs(f[1] + y0 - py) <= 2
                                                     for f in found))
        report(found, sys.argv[2], 'control strip after planting 20 dots: %d of 20 found' % hits)
        return
    report(find(a), sys.argv[2], sys.argv[1])


if __name__ == '__main__':
    main()
