"""Montage of a tile through focus (downsampled), to see what is in focus where.

usage: tile_montage.py <tile> <gain> <plane> [<plane> ...]
"""
import sys
import numpy as np
from PIL import Image
import tilelib as tl

name, gain = sys.argv[1], float(sys.argv[2])
planes = [int(p) for p in sys.argv[3:]]
c = tl.cube(name)
ims = []
for p in planes:
    rgb = tl.rgb_half(np.asarray(c[p]))
    a = tl.show(rgb, gain)
    im = Image.fromarray(a).resize((384, 384), Image.LANCZOS)
    ims.append(np.asarray(im))
row = np.concatenate(ims, axis=1)
out = f"C:/strehl-scratch/gs-quality/view/montage-{name}-g{gain:g}-{'_'.join(map(str, planes))}.png"
Image.fromarray(row).save(out)
print(out)
