"""Crops of linear masters or finished pictures at native scale, with one display transform per sheet.

python crop.py OUT.png --size 48 --scale 8 --gain G --at x,y [--at x,y] FILE [FILE ...]
Rows are places, columns are files. Linear 16-bit masters get value*gain, clipped, sRGB curve; 8-bit
pictures are shown as they are. Nearest-neighbour enlargement only.
"""
import argparse
import numpy as np
import tifffile
from PIL import Image


def load(path):
    if path.lower().endswith((".tif", ".tiff")):
        return tifffile.imread(path)
    return np.asarray(Image.open(path).convert("RGB"))


def show(a, gain):
    if a.dtype == np.uint8:
        return a
    v = a.astype(np.float32) / (65535.0 if a.dtype == np.uint16 else 1.0) * gain
    v = np.clip(v, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return np.round(v * 255).astype(np.uint8)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("files", nargs="+")
    p.add_argument("--size", type=int, default=48)
    p.add_argument("--scale", type=int, default=8)
    p.add_argument("--gain", type=float, default=1.0)
    p.add_argument("--at", action="append", required=True)
    a = p.parse_args()
    cols = []
    for f in a.files:
        im = load(f)
        cells = []
        for at in a.at:
            x, y = (int(t) for t in at.split(","))
            h = a.size // 2
            c = show(im[max(0, y - h):y + h, max(0, x - h):x + h, :3], a.gain)
            c = np.pad(c, ((0, a.size - c.shape[0]), (0, a.size - c.shape[1]), (0, 0)))
            cells.append(np.pad(c.repeat(a.scale, 0).repeat(a.scale, 1), ((0, 4), (0, 4), (0, 0)),
                                constant_values=128))
        cols.append(np.concatenate(cells, 0))
        del im
    Image.fromarray(np.concatenate(cols, 1)).save(a.out)


if __name__ == "__main__":
    main()
