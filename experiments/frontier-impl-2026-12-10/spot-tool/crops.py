"""Native crop pairs, before and after (lane spot-tool).

usage: python -I crops.py BEFORE.tiff AFTER.tiff OUT_PREFIX X,Y [X,Y ...]

For each centre (export pixels): a 300 px square from each export, the 16-bit codes reduced to 8 bits as
the JPEG path does (identical transform on both), placed side by side with a 4 px grey rule between them
(left before, right after). Also a x4 nearest-neighbour enlargement of the central 75 px. Prints each file
with its origin and the count of changed pixels and of non-black pixels in each crop.
"""
import sys

import numpy as np
import tifffile
from PIL import Image


def load(path):
    image = tifffile.imread(path)
    if image.ndim == 3 and image.shape[0] in (3, 4) and image.shape[-1] not in (3, 4):
        image = np.moveaxis(image, 0, -1)
    return ((image[..., :3].astype(np.uint32) + 128) // 257).astype(np.uint8)


def pair(a, b, rule=4):
    h = a.shape[0]
    grey = np.full((h, rule, 3), 96, np.uint8)
    return np.concatenate([a, grey, b], axis=1)


def main():
    before, after = load(sys.argv[1]), load(sys.argv[2])
    prefix = sys.argv[3]
    h, w = before.shape[:2]
    for spec in sys.argv[4:]:
        cx, cy = (int(v) for v in spec.split(","))
        x0 = min(max(cx - 150, 0), w - 300)
        y0 = min(max(cy - 150, 0), h - 300)
        a = before[y0:y0 + 300, x0:x0 + 300]
        b = after[y0:y0 + 300, x0:x0 + 300]
        name = f"{prefix}-{cx}-{cy}-native.png"
        Image.fromarray(pair(a, b)).save(name)
        changed = int((a != b).any(axis=2).sum())
        print(name, "origin", (x0, y0), "300 px", "changed", changed,
              "non-black before", int(a.any(axis=2).sum()), "after", int(b.any(axis=2).sum()))
        ex0, ey0 = cx - 37 - x0, cy - 37 - y0
        a4 = np.kron(a[ey0:ey0 + 75, ex0:ex0 + 75], np.ones((4, 4, 1), np.uint8))
        b4 = np.kron(b[ey0:ey0 + 75, ex0:ex0 + 75], np.ones((4, 4, 1), np.uint8))
        name4 = f"{prefix}-{cx}-{cy}-x4.png"
        Image.fromarray(pair(a4, b4)).save(name4)
        print(name4, "origin", (cx - 37, cy - 37), "75 px x4")


if __name__ == "__main__":
    main()
