"""Native crops of linear masters, arms side by side, one display transform per crop.

  python master-crops.py OUT_PREFIX X,Y[,SIZE] [X,Y ...] --arm NAME=MASTER.tiff [--arm ...] [--gain G]

Each crop (SIZE px, default 384, unresampled) of every arm's linear master, left to
right in the order given with 4 px gaps, shown as linear times a scale (G over the
first arm's 99.5th percentile in that crop), clipped, sRGB gamma: the same transform
for every arm, so a tone curve refitted per render cannot move the comparison.
Writes one PNG per crop and prints origins, transform and each arm's mean absolute
difference from the first arm in that crop (linear units).
"""
import argparse

import numpy as np
import tifffile
from PIL import Image


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('crops', nargs='+')
    ap.add_argument('--arm', action='append', required=True)
    ap.add_argument('--gain', type=float, default=1.0)
    a = ap.parse_args()
    arms = [s.split('=', 1) for s in a.arm]
    images = {name: tifffile.memmap(p) if p.endswith('.tiff') else None for name, p in arms}
    for c in a.crops:
        v = [int(t) for t in c.split(',')]
        x, y, size = v[0], v[1], (v[2] if len(v) > 2 else 384)
        tiles = [np.asarray(images[n][y:y + size, x:x + size, :3], dtype=np.float32) for n, _ in arms]
        scale = a.gain / max(float(np.percentile(tiles[0], 99.5)), 1e-12)
        panel = np.full((size, len(tiles) * (size + 4) - 4, 3), 255, np.uint8)
        for j, t in enumerate(tiles):
            panel[:, j * (size + 4):j * (size + 4) + size] = (srgb(t * scale) * 255 + 0.5).astype(np.uint8)
        name = f'{a.out}-x{x}-y{y}-{size}.png'
        Image.fromarray(panel).save(name)
        diffs = [f'{n} {float(np.abs(t - tiles[0]).mean()):.3g}' for (n, _), t in zip(arms[1:], tiles[1:])]
        print(f'({x}, {y}) {size} px: linear x {scale:.4g}, sRGB gamma; arms {[n for n, _ in arms]}; '
              f'mean |arm - {arms[0][0]}|: {", ".join(diffs)} -> {name}')


if __name__ == '__main__':
    main()
