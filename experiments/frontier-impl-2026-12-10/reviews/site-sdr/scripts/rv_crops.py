"""Reviewer's crops (review of lane site-sdr). Reads only; writes PNGs to OUT.

Per photograph and size: three native panels side by side, 6 grey pixels apart, each at most 400 px:
  left   Strehl's SDR export reduced to the size's grid by an area average in linear light, 8-bit
  middle the size as built today (tone map of the HDR export)
  right  the size as the new script builds it (from the SDR export)
The window is the one with the most bright detail (reference luminance above 0.35) at that size.
Same display transform for all: the decoded sRGB codes, as they are. The file name gives origin and size.

  python rv_crops.py OUT TAG...
"""
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv_measure import S, W709, area, dec, enc, read, tier_files  # noqa: E402


def window(lum, s):
    h, w = lum.shape
    sy, sx = min(s, h), min(s, w)
    ii = np.pad((lum > 0.35).astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    best, at = -1, (0, 0)
    for y in range(0, h - sy + 1, 8):
        for x in range(0, w - sx + 1, 8):
            v = ii[y + sy, x + sx] - ii[y, x + sx] - ii[y + sy, x] + ii[y, x]
            if v > best:
                best, at = v, (x, y)
    return at, sx, sy


def main():
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for tag in sys.argv[2:]:
        code, top = read(S / 'dev' / tag / 'sdr.avif')
        full = dec(code.astype(np.float32) / top); del code
        today, new = tier_files('staging-old-p', tag), tier_files('staging-new-p', tag)
        for size in ('thumb', 'medium', 'large'):
            n8, _ = read(new[size]); t8, _ = read(today[size])
            h, w = n8.shape[:2]
            ref = area(full, (w, h))
            (x, y), sx, sy = window(ref @ W709, 400)
            r8 = np.round(enc(ref) * 255).astype(np.uint8)
            gap = np.full((sy, 6, 3), 128, np.uint8)
            panel = np.hstack([r8[y:y + sy, x:x + sx], gap, t8[y:y + sy, x:x + sx], gap, n8[y:y + sy, x:x + sx]])
            name = f'rv-{tag}-{size}-x{x}-y{y}-s{max(sx, sy)}-sdrexport-linear-vs-today-vs-new.png'
            Image.fromarray(panel, 'RGB').save(out / name)
            print(name, flush=True)
        del full


if __name__ == '__main__':
    main()
