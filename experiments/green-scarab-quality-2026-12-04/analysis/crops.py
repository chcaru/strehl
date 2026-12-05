"""Native crops from a 16-bit sRGB result or float linear master.

usage: crops.py <tiff> <out_dir> <tag> <gain> x,y,w,h[,zoom] ...
gain applies in linear light (for the sRGB file it is applied after decoding the curve).
"""
import sys
import numpy as np
import tifffile
from PIL import Image


def srgb_to_lin(v):
    v = v.astype(np.float32) / 65535.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


src, out, tag, gain = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
img = tifffile.memmap(src) if True else None
try:
    img = tifffile.memmap(src)
except Exception:
    img = tifffile.imread(src)
print("shape", img.shape, img.dtype)
for spec in sys.argv[5:]:
    p = [int(float(t)) for t in spec.split(",")]
    x, y, w, h = p[:4]
    zoom = p[4] if len(p) > 4 else 1
    c = np.asarray(img[y:y + h, x:x + w, :3])
    if c.dtype == np.uint16:
        lin = srgb_to_lin(c)
    else:
        lin = c.astype(np.float32)
    v = (lin_to_srgb(lin * gain) * 255 + 0.5).astype(np.uint8)
    im = Image.fromarray(v)
    if zoom != 1:
        im = im.resize((w * zoom, h * zoom), Image.NEAREST)
    name = f"{out}/{tag}-{x}-{y}-{w}x{h}-z{zoom}-g{gain:g}.png"
    im.save(name)
    print(name, "lin max", float(lin.max()), "p99", float(np.percentile(lin, 99)), "median", float(np.median(lin)))
