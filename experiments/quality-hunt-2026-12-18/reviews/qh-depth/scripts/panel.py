"""Native crops side by side, no resampling, with a 4 px grey rule between panels.

usage: python panel.py <out.png> <x> <y> <w> <h> <img1> [<img2> ...]
An image argument may be `img.png@dx,dy` to take its crop at (x + dx, y + dy), or
`diff|a.png|b.png` for |a - b| x 4 on the green (grey), or `lift|img.png` for the image x 8 (linear on
the 8-bit values, clipped), to show near-black.
"""
import sys

import cv2
import numpy as np


def load(spec, x, y, w, h):
    if spec.startswith("diff|"):
        _, a, b = spec.split("|", 2)
        A = load(a, x, y, w, h).astype(np.int16)
        B = load(b, x, y, w, h).astype(np.int16)
        d = np.clip(np.abs(A[..., 1] - B[..., 1]) * 4, 0, 255).astype(np.uint8)
        return np.repeat(d[..., None], 3, 2)
    if spec.startswith("lift|"):
        return np.clip(load(spec[5:], x, y, w, h).astype(np.int32) * 8, 0, 255).astype(np.uint8)
    dx = dy = 0
    if "@" in spec:
        spec, off = spec.rsplit("@", 1)
        dx, dy = (int(v) for v in off.split(","))
    im = cv2.imread(spec)
    return im[y + dy:y + dy + h, x + dx:x + dx + w]


def main():
    out = sys.argv[1]
    x, y, w, h = (int(v) for v in sys.argv[2:6])
    tiles = [load(s, x, y, w, h) for s in sys.argv[6:]]
    gap = np.full((h, 4, 3), 96, np.uint8)
    row = []
    for i, t in enumerate(tiles):
        row.append(t)
        if i < len(tiles) - 1:
            row.append(gap)
    cv2.imwrite(out, np.concatenate(row, 1))


if __name__ == "__main__":
    main()
