"""Native-scale crops for the matte comparison: unkeyed | today | matted, each at the develop's own
transform (sRGB as developed) and a lifted copy (linear x 16, sRGB-encoded) below, to show the collar.

usage: python mattecrops.py <tag> <today.tiff> <unkeyed.tiff> <matted.tiff> <out dir> x,y[,size] ...
"""
import os
import sys

import cv2
import numpy as np
import tifffile


def lift(a16, k=16.0):
    v = a16.astype(np.float32) / 65535.0
    l = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4) * k
    l = np.clip(l, 0, 1)
    s = np.where(l <= 0.0031308, 12.92 * l, 1.055 * np.power(l, 1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)


def main():
    tag, tp, up, mp, od = sys.argv[1:6]
    os.makedirs(od, exist_ok=True)
    ims = [tifffile.imread(p, maxworkers=4) for p in (up, tp, mp)]
    for spec in sys.argv[6:]:
        p = [int(v) for v in spec.split(",")]
        x, y = p[0], p[1]
        s = p[2] if len(p) > 2 else 384
        tiles = [im[y:y + s, x:x + s] for im in ims]
        top = np.concatenate([(t / 257).astype(np.uint8) for t in tiles], 1)
        bot = np.concatenate([lift(t) for t in tiles], 1)
        sep = np.full((4, top.shape[1], 3), 128, np.uint8)
        out = np.concatenate([top, sep, bot], 0)
        cv2.imwrite(os.path.join(od, f"{tag}-matte-x{x}-y{y}-{s}px.png"), out[..., ::-1])


if __name__ == "__main__":
    main()
