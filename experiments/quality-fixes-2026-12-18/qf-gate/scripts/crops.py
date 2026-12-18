"""Lane qf-gate: native crops of a pair of scene-linear masters (switch off and on) under ONE display transform.

    python -I crops.py <out dir> <tag> <off master> <on master> <off render log> [n]

Transform, identical for both panels: (v - black) / (white - black), clipped, sRGB encoded, with black and white
the off render's own tone points (its log line "tone: black B, white W (linear)") or, without one, the off
master's luminance at its 0.1st and 99.9th percentiles; the masters are BT.709 linear.
Windows of 384 px on a grid over the frame; the n windows (default 3) with the largest fine-band difference
between the two masters (a 3x3 Laplacian of luminance, its mean square of off minus on), non-overlapping, are cut
from both masters at native scale (no resampling). Writes <tag>-off-x<X>-y<Y>-384px.png and the same for on, and
prints one caption line per pair with the window's fine-band energy in each arm (the on arm's over the off arm's).
"""
import os
import re
import sys

import numpy as np
import tifffile
from PIL import Image

S = 384


def enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def lum(m):
    return 0.2126 * m[..., 0] + 0.7152 * m[..., 1] + 0.0722 * m[..., 2]


def lap(y):
    return 4 * y[1:-1, 1:-1] - y[:-2, 1:-1] - y[2:, 1:-1] - y[1:-1, :-2] - y[1:-1, 2:]


def main(out, tag, off, on, log, n=3):
    text = open(log, encoding='utf-8', errors='replace').read()
    t = re.findall(r'tone: black ([\d.eE+-]+), white ([\d.eE+-]+) \(linear\)', text)
    a = tifffile.memmap(off)
    b = tifffile.memmap(on)
    if t:
        black, white = float(t[-1][0]), float(t[-1][1])
    else:
        # No tone line (a one-plane render): the off master's own luminance, every 4th site, 0.1st and 99.9th
        # percentiles; the same numbers for both panels.
        y = lum(np.asarray(a[::4, ::4, :3], dtype=np.float64))
        black, white = (float(v) for v in np.percentile(y, [0.1, 99.9]))
    assert a.shape == b.shape, (a.shape, b.shape)
    h, w = a.shape[:2]
    scores = []
    for y in range(0, h - S + 1, S):
        la = lap(lum(np.asarray(a[y:y + S, :, :3], dtype=np.float64)))
        lb = lap(lum(np.asarray(b[y:y + S, :, :3], dtype=np.float64)))
        for x in range(0, w - S + 1, S):
            sa, sb = la[:, x:x + S - 2], lb[:, x:x + S - 2]
            scores.append((float(np.mean((sa - sb) ** 2)), float(np.mean(sa ** 2)), float(np.mean(sb ** 2)), x, y))
    scores.sort(reverse=True)
    os.makedirs(out, exist_ok=True)
    print('tone black %g white %g; windows %d of %d px' % (black, white, len(scores), S))
    for d, ea, eb, x, y in scores[:n]:
        for arm, m in (('off', a), ('on', b)):
            lin = np.asarray(m[y:y + S, x:x + S, :3], dtype=np.float64)
            e = enc((lin - black) / (white - black))
            fn = os.path.join(out, '%s-%s-x%d-y%d-%dpx.png' % (tag, arm, x, y, S))
            Image.fromarray((e * 255 + 0.5).astype(np.uint8)).save(fn)
        print('%s x%d y%d %dpx: fine-band difference %.3g; fine-band energy off %.3g on %.3g (on/off %.2f)' % (
            tag, x, y, S, d, ea, eb, eb / ea if ea > 0 else float('nan')))


if __name__ == '__main__':
    main(*sys.argv[1:6], *([int(sys.argv[6])] if len(sys.argv) > 6 else []))
