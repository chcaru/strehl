# python diffcrop.py <out.png> <x> <y> <size> <off master> <on master> [--white=<v>]
"""Native crops (no resampling), luminance, one display transform (white at the off master's
99.5th percentile in the crop, sRGB curve): off, on, and (on - off) shown as grey 128 + 4 x the
difference in display units (signed, clipped)."""
import sys
import numpy as np, tifffile
from PIL import Image, ImageDraw

out, X, Y, S = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)
a = np.asarray(tifffile.memmap(sys.argv[5])[Y:Y + S, X:X + S, :3]).astype(np.float32) @ LW
b = np.asarray(tifffile.memmap(sys.argv[6])[Y:Y + S, X:X + S, :3]).astype(np.float32) @ LW
wa = [s for s in sys.argv[7:] if s.startswith('--white=')]
white = float(wa[0][8:]) if wa else float(np.percentile(a, 99.5))


def tone(v):
    v = np.clip(v / white, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


d = np.clip(128 + 4 * 255 * (tone(b) - tone(a)), 0, 255).astype(np.uint8)
panels = [('off', (tone(a) * 255 + .5).astype(np.uint8)), ('on', (tone(b) * 255 + .5).astype(np.uint8)), ('on-off x4', d)]
img = Image.new('L', (3 * S + 8, S + 14), 0)
for i, (lab, p) in enumerate(panels):
    img.paste(Image.fromarray(p), (i * (S + 4), 14))
    ImageDraw.Draw(img).text((i * (S + 4) + 2, 1), f'{lab} ({X},{Y}) {S}px', fill=255)
img.save(out)
print(out, 'white', white)
