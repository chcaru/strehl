"""A single in-focus frame against the merged master at the same place, same display.

usage: frame_vs_merge.py <tile> <plane> <tx> <ty> <w> <h> <gain> [zoom]
 (tx, ty, w, h in full-resolution tile pixels). Finds the place in the master by template matching.
"""
import sys
import cv2
import numpy as np
import tifffile
from PIL import Image
import tilelib as tl

name, plane = sys.argv[1], int(sys.argv[2])
tx, ty, w, h = (int(v) for v in sys.argv[3:7])
if plane < 0:
    c0 = tl.cube(name)
    es = [float(tl.fine_energy(tl.green(np.asarray(c0[k][ty:ty + h, tx:tx + w]))).mean()) for k in range(c0.shape[0])]
    plane = int(np.argmax(es))
    print("sharpest plane for this region:", plane)
gain = float(sys.argv[7])
zoom = int(sys.argv[8]) if len(sys.argv) > 8 else 1
MASTER = "C:/Users/chris/Pictures/Strehl/strehl-1796271674418-97020-0/master.tiff"

cfa = np.asarray(tl.cube(name)[plane])
bayer = np.clip(cfa.astype(np.float32) - tl.BLACK, 0, None)
rgb16 = cv2.cvtColor(np.clip(bayer * 4, 0, 65535).astype(np.uint16), cv2.COLOR_BayerBG2RGB_EA).astype(np.float32) / 4.0
frame = rgb16 / tl.PIN * tl.WB[None, None, :]
crop = frame[ty:ty + h, tx:tx + w]

x0, y0 = tl.META["tiles"][name]
# predicted place in the master: visible RAW -> active area (about 30, 20) -> crop scale 0.9815 about the centre
cx, cy = 4752.0, 3168.0
px = (x0 + tx - 30 - cx) / 0.9815 + cx
py = (y0 + ty - 20 - cy) / 0.9815 + cy
m = tifffile.memmap(MASTER)
S = 160
sx, sy = int(px) - S, int(py) - S
region = np.asarray(m[sy:sy + h + 2 * S + 40, sx:sx + w + 2 * S + 40, :3]).astype(np.float32)


def feat(a):
    g = np.log1p(np.clip(a[..., 1], 0, None) * 200.0)
    return (g - cv2.GaussianBlur(g, (0, 0), 6)).astype(np.float32)


res = cv2.matchTemplate(feat(region), feat(crop), cv2.TM_CCOEFF_NORMED)
_, score, _, loc = cv2.minMaxLoc(res)
mx, my = loc
print("match score", round(float(score), 3), "offset from prediction", mx - S, my - S)
mc = region[my:my + h, mx:mx + w]
# the master is BT.709 after the matrix; the frame is camera RGB with white balance only: tones compare, colours differ
both = np.concatenate([tl.lin_to_srgb8(crop * gain), np.zeros((h, 6, 3), np.uint8), tl.lin_to_srgb8(mc * gain)], axis=1)
im = Image.fromarray(both)
if zoom != 1:
    im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
out = f"C:/strehl-scratch/gs-quality/view/fvm-{name}-p{plane}-{tx}-{ty}-g{gain:g}-z{zoom}.png"
im.save(out)
print(out, "master place", sx + mx, sy + my)
