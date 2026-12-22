"""qf-specks: native crops side by side, one display transform for every panel.

    python -I crop.py <out png> <size> <zoom> <lift> <panel> [<panel> ...]

A panel: file.avif@x,y (the crop's centre) or file.tiff@x,y,white (a linear master, BT.709; white = the value shown as
display white). An AVIF is decoded from PQ to nits; 203 nits is display white; Rec.2020 is taken to BT.709 and clipped;
sRGB curve, 8 bit. lift multiplies the light first (1 = as seen). zoom repeats pixels (nearest neighbour)."""
import sys
import numpy as np
import tifffile
from PIL import Image
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pic

out, size, zoom, lift = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
T = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
seen, tiles = {}, []
for a in sys.argv[5:]:
    f, at = a.rsplit('@', 1)
    at = [float(v) for v in at.split(',')]
    if f not in seen:
        seen[f] = pic.nits(f) if f.endswith('.avif') else tifffile.memmap(f, mode='r')
    I = seen[f]
    x0, y0 = int(np.clip(round(at[0]) - size // 2, 0, I.shape[1] - size)), int(np.clip(round(at[1]) - size // 2, 0, I.shape[0] - size))
    c = np.asarray(I[y0:y0 + size, x0:x0 + size, :3], np.float64)
    c = (c / 203.0) @ T.T if f.endswith('.avif') else c / at[2]
    c = np.clip(c * lift, 0, 1)
    c = np.where(c <= .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)
    p = np.round(c * 255).astype(np.uint8).repeat(zoom, 0).repeat(zoom, 1)
    print('%s origin (%d, %d) size %d brightest code %d' % (f.rsplit('/', 1)[-1], x0, y0, size, p.max()))
    tiles += [p, np.full((p.shape[0], 6, 3), 128, np.uint8)]
Image.fromarray(np.concatenate(tiles[:-1], 1)).save(out)
