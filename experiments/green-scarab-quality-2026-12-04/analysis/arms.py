"""Side-by-side native crops of bench arms.

usage: arms.py <crop> <x> <y> <w> <h> <gain> <zoom> <tag> [<tag> ...]
 (x, y relative to the crop's origin). Also prints rms difference of each arm against the first.
"""
import sys
import numpy as np
from PIL import Image

ROOT = "C:/strehl-scratch/gs-quality/bench/out"
crop, x, y, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
gain, zoom = float(sys.argv[6]), int(sys.argv[7])
tags = sys.argv[8:]


def lin_to_srgb8(v):
    v = np.clip(v, 0, 1)
    s = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)


tiles = []
first = None
for t in tags:
    if t == "owner":
        import tifffile
        from bench_crops import CROPS
        cx, cy, cw, ch = CROPS[crop]
        m = tifffile.memmap("C:/Users/chris/Pictures/Strehl/strehl-1796271674418-97020-0/master.tiff")
        a = np.asarray(m[cy:cy + ch, cx:cx + cw, :3]).astype(np.float32)
    else:
        a = np.load(f"{ROOT}/{t}/crops.npz")[crop]
    c = a[y:y + h, x:x + w]
    if first is None:
        first = c
    else:
        d = c - first
        print(f"{t}: rms diff vs {tags[0]} {float(np.sqrt((d * d).mean())):.5f}  max abs {float(np.abs(d).max()):.4f}  min value {float(c.min()):.4f}")
    tiles.append(lin_to_srgb8(c * gain))
    tiles.append(np.zeros((h, 4, 3), np.uint8))
row = np.concatenate(tiles[:-1], axis=1)
im = Image.fromarray(row)
if zoom != 1:
    im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
out = f"C:/strehl-scratch/gs-quality/view/arms-{crop}-{x}-{y}-g{gain:g}-z{zoom}-{'_'.join(tags)}.png"
im.save(out)
print(out)
