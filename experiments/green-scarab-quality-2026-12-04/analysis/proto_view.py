"""View the surface prototype against the engine's merge and one frame.

usage: proto_view.py <tag> <tile> <u> <v> <w> <h> <gain> [zoom]   (u, v, w, h in plane px of the tile)
Row: single frame at the surface's median plane | free selection | surface-constrained | engine master (owner's render).
"""
import sys
import numpy as np
import tifffile
from PIL import Image
import tilelib as tl

tag, name = sys.argv[1], sys.argv[2]
u, v, w, h = (int(a) for a in sys.argv[3:7])
gain = float(sys.argv[7])
zoom = int(sys.argv[8]) if len(sys.argv) > 8 else 4
z = np.load(f"{tl.ROOT}/proto-{tag}.npz")
cube = np.load(f"{tl.ROOT}/proto-{tag}-cube.npy", mmap_mode="r")
k0 = int(z["k0"])
surf = z["surf"][v:v + h, u:u + w]
kmid = int(round(float(np.median(surf))))
print("surface plane here: median", kmid + k0, "range", float(surf.min()) + k0, float(surf.max()) + k0)


def disp(a):
    return tl.lin_to_srgb8(a / tl.PIN * tl.WB[None, None, :] * gain)


def up(a8, f):
    return np.asarray(Image.fromarray(a8).resize((a8.shape[1] * f, a8.shape[0] * f), Image.NEAREST))


single = disp(np.asarray(cube[kmid][v:v + h, u:u + w]))
free = disp(z["comp_free"][v:v + h, u:u + w])
sf = disp(z["comp_surf"][v:v + h, u:u + w])
x0, y0 = tl.META["tiles"][name]
px, py = (x0 - 30) / 2 + u, (y0 - 20) / 2 + v
mx = int(round(((px - 2376) / 0.9815 + 2376) * 2))
my = int(round(((py - 1584) / 0.9815 + 1584) * 2))
mw, mh = int(round(w / 0.9815 * 2)), int(round(h / 0.9815 * 2))
m = tifffile.memmap("C:/Users/chris/Pictures/Strehl/strehl-1796271674418-97020-0/master.tiff")
mc = np.asarray(m[my:my + mh, mx:mx + mw, :3]).astype(np.float32)
# master is BT.709 scene-linear with base full scale near 1: show with the same gain
eng = tl.lin_to_srgb8(mc * gain)
eng = np.asarray(Image.fromarray(eng).resize((w * zoom, h * zoom), Image.LANCZOS if zoom < 2 else Image.BICUBIC))
gap = np.zeros((h * zoom, 6, 3), np.uint8)
row = np.concatenate([up(single, zoom), gap, up(free, zoom), gap, up(sf, zoom), gap, eng], axis=1)
out = f"C:/strehl-scratch/gs-quality/view/proto-{tag}-{u}-{v}-g{gain:g}.png"
Image.fromarray(row).save(out)
print(out, row.shape)
