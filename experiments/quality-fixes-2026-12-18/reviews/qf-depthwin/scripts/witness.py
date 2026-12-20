"""qf-review-depthwin: the in-focus witness. A single plane rendered alone (own alignment) is registered to today per
region by phase correlation of log green over 512 px about the region; then each region is read in today, the arm
and the plane, at the same scene place.

    python -I witness.py glare <set.npz> <today> <arm> <plane master> [min px]
        per glare component (from the set) of min px or more (default 1000): mean luma over its pixels in today, the
        arm and the plane (registered), the registration peak; and the union's totals
    python -I witness.py tiles <today> <arm> <plane master> <x,y[,size]> [...]
        per tile (default 64 px): mean luma and the finest band-pass rms (sigma 0.7 to 1.4) in today, arm, plane
    python -I witness.py crop <out.png> <x> <y> <size> <gain> <zoom> <today> <arm> <plane master>
        native crops, the plane registered, one display transform (pair.py's)
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def shift(ref, m, cx, cy, size=512):
    H, W = ref.shape[:2]
    x = int(min(max(cx - size // 2, 0), W - size))
    y = int(min(max(cy - size // 2, 0), H - size))
    a = np.log(np.maximum(np.asarray(ref[y:y + size, x:x + size, 1]).astype(np.float64), 1e-4))
    b = np.log(np.maximum(np.asarray(m[y:y + size, x:x + size, 1]).astype(np.float64), 1e-4))
    a -= a.mean()
    b -= b.mean()
    win = np.outer(np.hanning(size), np.hanning(size))
    fa, fb = np.fft.fft2(a * win), np.fft.fft2(b * win)
    r = fb * np.conj(fa)
    c = np.real(np.fft.ifft2(r / np.maximum(np.abs(r), 1e-12)))
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    return (int(ix if ix < size // 2 else ix - size), int(iy if iy < size // 2 else iy - size), float(c.max()))


def read(m, x, y, w, h):
    return np.asarray(m[y:y + h, x:x + w]).astype(np.float32)


def cmd_glare(setfile, pt, pa, pp, minpx=1000):
    z = np.load(setfile)
    shape = tuple(z['shape'])
    mask = np.unpackbits(z['mask'])[:shape[0] * shape[1]].reshape(shape).astype(bool)
    mt, ma, mp = (tifffile.memmap(p, mode='r') for p in (pt, pa, pp))
    lab, n = ndi.label(mask, structure=np.ones((3, 3)))
    objs = ndi.find_objects(lab)
    tot = np.zeros(3)
    cnt = 0
    print('glare set %s; plane %s' % (setfile, pp))
    for i, sl in enumerate(objs, 1):
        sy, sx = sl
        m = lab[sl] == i
        if m.sum() < minpx:
            continue
        cx, cy = (sx.start + sx.stop) // 2, (sy.start + sy.stop) // 2
        dx, dy, pk = shift(mt, mp, cx, cy)
        y0, x0, h, w = sy.start, sx.start, sy.stop - sy.start, sx.stop - sx.start
        vt = (read(mt, x0, y0, w, h) @ LUMA)[m]
        va = (read(ma, x0, y0, w, h) @ LUMA)[m]
        vp = (read(mp, x0 + dx, y0 + dy, w, h) @ LUMA)[m]
        tot += [vt.sum(), va.sum(), vp.sum()]
        cnt += m.sum()
        print('  %5d px at (%d, %d): today %.4f arm %.4f plane %.4f (plane shift %+d,%+d peak %.2f); arm/today %.2f '
              'plane/today %.2f' % (m.sum(), x0, y0, vt.mean(), va.mean(), vp.mean(), dx, dy, pk,
                                    va.mean() / vt.mean(), vp.mean() / vt.mean()))
    if cnt:
        t, a, p = tot / cnt
        print('  union %d px: today %.4f arm %.4f plane %.4f; arm/today %.3f plane/today %.3f' % (
            cnt, t, a, p, a / t, p / t))


def band(y):
    return ndi.gaussian_filter(y, 0.7) - ndi.gaussian_filter(y, 1.4)


def cmd_tiles(pt, pa, pp, specs):
    mt, ma, mp = (tifffile.memmap(p, mode='r') for p in (pt, pa, pp))
    for s in specs:
        v = [int(a) for a in s.split(',')]
        x, y = v[0], v[1]
        size = v[2] if len(v) > 2 else 64
        dx, dy, pk = shift(mt, mp, x + size // 2, y + size // 2)
        out = []
        for m, ox, oy in ((mt, 0, 0), (ma, 0, 0), (mp, dx, dy)):
            yy = read(m, x + ox - 8, y + oy - 8, size + 16, size + 16) @ LUMA
            b = band(yy)[8:-8, 8:-8]
            out.append((yy[8:-8, 8:-8].mean(), np.sqrt((b ** 2).mean())))
        print('tile (%d, %d) %d px, plane shift %+d,%+d peak %.2f: mean today %.4f arm %.4f plane %.4f; band-1 rms '
              'today %.5f arm %.5f plane %.5f' % (x, y, size, dx, dy, pk, out[0][0], out[1][0], out[2][0], out[0][1],
                                                  out[1][1], out[2][1]))


def show(a, gain):
    v = np.maximum(a * gain, 0)
    k = np.where(v < 0.8, v, 0.8 + 0.2 * (1 - np.exp(-(v - 0.8) / 0.2)))
    s = np.where(k <= 0.0031308, 12.92 * k, 1.055 * np.power(np.maximum(k, 0), 1 / 2.4) - 0.055)
    return (np.clip(s, 0, 1) * 255 + 0.5).astype(np.uint8)


def cmd_crop(out, x, y, size, gain, zoom, pt, pa, pp):
    from PIL import Image
    mt, ma, mp = (tifffile.memmap(p, mode='r') for p in (pt, pa, pp))
    dx, dy, pk = shift(mt, mp, x + size // 2, y + size // 2)
    panels = []
    for m, ox, oy in ((mt, 0, 0), (ma, 0, 0), (mp, dx, dy)):
        img = show(read(m, x + ox, y + oy, size, size), gain)
        panels.append(img.repeat(zoom, 0).repeat(zoom, 1))
    rule = np.full((panels[0].shape[0], 4, 3), 128, np.uint8)
    row = np.concatenate([panels[0], rule, panels[1], rule, panels[2]], axis=1)
    Image.fromarray(row).save(out)
    print(out, 'plane shift %+d,%+d peak %.2f' % (dx, dy, pk))


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'glare':
        cmd_glare(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], int(sys.argv[6]) if len(sys.argv) > 6 else 1000)
    elif c == 'tiles':
        cmd_tiles(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
    elif c == 'crop':
        cmd_crop(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6]),
                 int(sys.argv[7]), sys.argv[8], sys.argv[9], sys.argv[10])
