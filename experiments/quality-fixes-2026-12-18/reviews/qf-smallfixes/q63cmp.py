"""Review qf-smallfixes, Q63: where two linear masters differ, and what colour the changed pixels take.

    python -I q63cmp.py <a master> <b master> <out prefix> [crop half size]
    python -I q63cmp.py control <out prefix>

Writes <prefix>.txt: the count of changed pixels (any change of a float sample), their components (8-connected,
size, bbox, largest change) and, over the largest component, the mean R, G, B of each master and its green share
G / max(R, B) (a violet or magenta flame reads low; a lift of a clipped green raises it). Writes <prefix>-a.png and
<prefix>-b.png: native crops round the largest component, identical display transform on both (each sample divided
by the larger master's 99.5th percentile in the crop, clipped to 1, sRGB curve, 8 bits). The control plants a
change in a copy and must find exactly it.
"""
import sys

import numpy as np
from scipy import ndimage as ndi


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def compare(a, b, prefix, half=192):
    h, w = a.shape[:2]
    mask = np.zeros((h, w), bool)
    peak = np.zeros((h, w), np.float32)
    for y0 in range(0, h, 512):
        aa = np.asarray(a[y0:y0 + 512], dtype=np.float32)
        bb = np.asarray(b[y0:y0 + 512], dtype=np.float32)
        d = np.abs(aa - bb).max(axis=2)
        mask[y0:y0 + d.shape[0]] = d > 0
        peak[y0:y0 + d.shape[0]] = d
    lab, n = ndi.label(mask, structure=np.ones((3, 3), bool))
    rows = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        sub = lab[sl] == i
        rows.append((int(sub.sum()), sl[1].start, sl[0].start, sl[1].stop, sl[0].stop, float(peak[sl][sub].max()), i))
    rows.sort(key=lambda r: -r[0])
    lines = ['# changed pixels %d of %d, components %d' % (mask.sum(), mask.size, n),
             '# components: size x0 y0 x1 y1 largest_change']
    lines += ['C\t%d\t%d\t%d\t%d\t%d\t%.6g' % r[:6] for r in rows[:30]]
    if rows:
        size, x0, y0, x1, y1, _, i = rows[0]
        sl = (slice(y0, y1), slice(x0, x1))
        sub = lab[sl] == i
        for name, m in (('a', a), ('b', b)):
            px = np.asarray(m[sl], dtype=np.float64)[sub]
            mean = px.mean(axis=0)
            share = px[:, 1] / np.maximum(np.maximum(px[:, 0], px[:, 2]), 1e-12)
            lines.append('%s mean RGB over the largest component %.5g %.5g %.5g; green share G/max(R,B) median %.4f '
                         'p10 %.4f p90 %.4f' % (name, *mean, np.median(share), np.percentile(share, 10),
                                                 np.percentile(share, 90)))
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        cy0, cx0 = max(0, cy - half), max(0, cx - half)
        ca = np.asarray(a[cy0:cy0 + 2 * half, cx0:cx0 + 2 * half], dtype=np.float32)
        cb = np.asarray(b[cy0:cy0 + 2 * half, cx0:cx0 + 2 * half], dtype=np.float32)
        scale = max(np.percentile(ca, 99.5), np.percentile(cb, 99.5), 1e-12)
        from PIL import Image
        for name, c in (('a', ca), ('b', cb)):
            Image.fromarray((srgb(c / scale) * 255 + 0.5).astype(np.uint8)).save('%s-%s.png' % (prefix, name))
        lines.append('crop origin x %d y %d size %d x %d; display: / %.6g (99.5th percentile, larger master), '
                     'clip 1, sRGB' % (cx0, cy0, ca.shape[1], ca.shape[0], scale))
    open(prefix + '.txt', 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines[:8] + lines[-3:]))
    return int(mask.sum())


def main():
    if sys.argv[1] == 'control':
        rng = np.random.default_rng(3)
        a = rng.random((600, 700, 3)).astype(np.float32)
        b = a.copy()
        b[100:110, 200:205, 1] *= 1.5
        n = compare(a, b, sys.argv[2], half=40)
        print('CONTROL', 'PASS' if n == 50 else 'FAIL', n)
        return
    import tifffile
    a = tifffile.memmap(sys.argv[1], mode='r')
    b = tifffile.memmap(sys.argv[2], mode='r')
    assert a.shape == b.shape, (a.shape, b.shape)
    compare(a, b, sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 192)


if __name__ == '__main__':
    main()
