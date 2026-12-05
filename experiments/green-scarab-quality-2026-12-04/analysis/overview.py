"""Overview and native crops of a rendered result (sRGB 16-bit TIFF) and its linear master.

usage: overview.py <result.tiff> <out_dir> [tag]
"""
import sys
import numpy as np
import tifffile
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
tag = sys.argv[3] if len(sys.argv) > 3 else "result"
img = tifffile.imread(src)
print("shape", img.shape, img.dtype, "min", img.min(), "max", img.max())
if img.dtype == np.uint16:
    a8 = (img >> 8).astype(np.uint8)
else:
    a = np.clip(img, 0, None)
    a = a / np.percentile(a, 99.9)
    a8 = (np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
h, w = a8.shape[:2]
im = Image.fromarray(a8[..., :3])
ov = im.resize((1900, int(1900 * h / w)), Image.LANCZOS)
ov.save(f"{out}/{tag}-overview.jpg", quality=92)
print("overview saved", ov.size)
