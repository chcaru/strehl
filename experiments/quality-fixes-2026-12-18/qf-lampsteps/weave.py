"""qf-lampsteps, question 3: the four-shot weave a member's gain error leaves in a linear master.

    python -I weave.py <master.tiff> [<master.tiff> ...] [--tiles N] [--plant G]

A four-shot group gives each output pixel its red from one member, its blue from another and its green from
two, chosen by the pixel's parity class (x & 1, y & 1). A member whose light differs by g therefore scales
one parity class of red, one of blue and two half-weights of green: a 2 x 2 periodic pattern in each colour.
Per 64 x 64 tile and colour, each pixel is divided by the 2 x 2 box mean that contains it (one pixel of each
class), and the four class means of that ratio are taken; the weave is their range (max - min). Only smooth,
lit tiles count: mean at least 0.02 of the master's 99.9th percentile in every colour, no value at or above
0.95 of the master's maximum, and the tile's own 2 x 2 box means varying by under 5 % (std over mean). The
median and 90th percentile over counted tiles are printed per colour.

Fooled by: real scene structure at the pixel scale (a hair, a scale edge) reads as weave (the smoothness
test keeps most of it out); resampling at the gather blurs a weave down (a stack's planes are warped); a
weave common to every plane of a stack is not a light step (the shift's own CFA mismatch, a fixed pattern).
With --plant G the first master's red class (0, 0) is multiplied by G before measuring (control).
"""
import sys

import numpy as np
import tifffile


def weave(img, tiles=None, rng=None):
    h, w, _ = img.shape
    t = 64
    p999 = np.percentile(img[::7, ::7], 99.9, axis=(0, 1))
    top = img[::7, ::7].max()
    out = {c: [] for c in range(3)}
    ys = range(0, h - t + 1, t)
    xs = range(0, w - t + 1, t)
    for y in ys:
        for x in xs:
            a = img[y:y + t, x:x + t].astype(np.float64)
            if (a >= 0.95 * top).any():
                continue
            m = a.reshape(t // 2, 2, t // 2, 2, 3).mean((1, 3))
            if (m.mean((0, 1)) < 0.02 * p999).any():
                continue
            if (m.std((0, 1)) / m.mean((0, 1)) > 0.05).any():
                continue
            box = np.repeat(np.repeat(m, 2, 0), 2, 1)
            r = a / box
            for c in range(3):
                cls = [r[py::2, px::2, c].mean() for py in (0, 1) for px in (0, 1)]
                out[c].append(max(cls) - min(cls))
    return out


def main():
    args = sys.argv[1:]
    plant = None
    if '--plant' in args:
        i = args.index('--plant')
        plant = float(args[i + 1])
        del args[i:i + 2]
    for k, p in enumerate(args):
        img = np.asarray(tifffile.imread(p)).astype(np.float32)
        if plant and k == 0:
            img[0::2, 0::2, 0] *= plant
        o = weave(img)
        line = []
        for c, name in enumerate('RGB'):
            v = np.array(o[c])
            line.append('%s n %d median %.4f p90 %.4f' % (name, len(v), np.median(v) if len(v) else np.nan,
                                                          np.percentile(v, 90) if len(v) else np.nan))
        print(p, ('planted %.3f ' % plant if plant and k == 0 else ''), ' | '.join(line), flush=True)


if __name__ == '__main__':
    main()
