"""Lane f3-focus: native A/B crops of two masters with one display transform.

  python crops.py <off.tiff> <on.tiff> <out prefix> <x> <y> [size=400] [--channel r|g|b]

Both masters are cut at the same origin (x, y) and size (at most 400 px, native, no resampling). One
display transform for both: linear values divided by the 99.5th percentile of the `off` crop (all
channels), clipped to [0, 1], then the sRGB transfer curve, 8 bits. With --channel the one channel is
shown as grey through the same curve (its own percentile, from `off`). Writes <prefix>-off.png,
<prefix>-on.png and <prefix>-ab.png (side by side, off left, a 4 px black rule between) and prints the
origin, size and scale.
"""
import sys

import numpy as np
import tifffile
from PIL import Image


def load(path):
    img = tifffile.imread(path)
    if img.ndim == 3 and img.shape[0] in (3, 4) and img.shape[-1] not in (3, 4):
        img = img.transpose(1, 2, 0)
    return img[..., :3].astype(np.float32)


def srgb(v):
    v = np.clip(v, 0.0, 1.0)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    channel = None
    if '--channel' in sys.argv:
        channel = 'rgb'.index(sys.argv[sys.argv.index('--channel') + 1])
        args.remove(sys.argv[sys.argv.index('--channel') + 1])
    off_p, on_p, prefix, x, y = args[:5]
    size = int(args[5]) if len(args) > 5 else 400
    assert size <= 400
    x, y = int(x), int(y)
    crops = [load(p)[y:y + size, x:x + size] for p in (off_p, on_p)]
    if channel is not None:
        crops = [c[..., channel:channel + 1].repeat(3, axis=2) for c in crops]
    scale = float(np.percentile(crops[0], 99.5))
    outs = []
    for name, c in zip(('off', 'on'), crops):
        u8 = (srgb(c / scale) * 255 + 0.5).astype(np.uint8)
        Image.fromarray(u8).save('%s-%s.png' % (prefix, name))
        outs.append(u8)
    rule = np.zeros((size, 4, 3), np.uint8)
    Image.fromarray(np.concatenate([outs[0], rule, outs[1]], axis=1)).save('%s-ab.png' % prefix)
    print('%s: origin (%d, %d), %d px, scale %.6g, channel %s' % (
        prefix, x, y, size, scale, 'all' if channel is None else 'rgb'[channel]))


if __name__ == '__main__':
    main()
