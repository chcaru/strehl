"""qf-depthwin: native crops of linear masters side by side, one display transform for every panel.

    python -I pair.py <out.png> <x> <y> <size> <gain> <zoom> <master>[@dx,dy] [...]

Transform (the same for every panel): v * gain, then a soft knee above 0.8 (0.8 + 0.2 (1 - exp(-(v - 0.8) / 0.2))),
then the sRGB curve, 8 bit; nearest-neighbour zoom by an integer. `@dx,dy` reads that master shifted (registration).
Panels are separated by a 4 px grey rule.
"""
import sys

import numpy as np
import tifffile
from PIL import Image


def show(a, gain):
    v = np.maximum(a * gain, 0)
    k = np.where(v < 0.8, v, 0.8 + 0.2 * (1 - np.exp(-(v - 0.8) / 0.2)))
    s = np.where(k <= 0.0031308, 12.92 * k, 1.055 * np.power(np.maximum(k, 0), 1 / 2.4) - 0.055)
    return (np.clip(s, 0, 1) * 255 + 0.5).astype(np.uint8)


def main():
    out, x, y, size, gain, zoom = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), \
        float(sys.argv[5]), int(sys.argv[6])
    panels = []
    for spec in sys.argv[7:]:
        path, dx, dy = spec, 0, 0
        if '@' in spec:
            path, sh = spec.rsplit('@', 1)
            dx, dy = (int(v) for v in sh.split(','))
        m = tifffile.memmap(path, mode='r')
        a = np.asarray(m[y + dy:y + dy + size, x + dx:x + dx + size]).astype(np.float32)
        img = show(a, gain)
        if zoom > 1:
            img = img.repeat(zoom, 0).repeat(zoom, 1)
        panels.append(img)
    h = panels[0].shape[0]
    rule = np.full((h, 4, 3), 128, np.uint8)
    row = panels[0]
    for p in panels[1:]:
        row = np.concatenate([row, rule, p], axis=1)
    Image.fromarray(row).save(out)
    print(out, row.shape)


if __name__ == '__main__':
    main()
