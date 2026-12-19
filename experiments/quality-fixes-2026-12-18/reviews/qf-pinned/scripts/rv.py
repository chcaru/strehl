"""Review of qh-atlas: decode once, view with one fixed transform.

  python -I rv.py cache <in.avif> <out.npy>            PQ codes (uint16, H x W x 3) to a .npy
  python -I rv.py over <in.npy> <out.png> <T> <f>      box-downscaled overview by f (orientation only)
  python -I rv.py crop <out.png> <T> <x> <y> <s> <z> <in.npy|in.tiff> [...]   s x s native crops side by side

Transforms are the lane's (crop.py), restated here so that the review does not import lane code:
  T1  PQ -> nits / 203 (reference white 1.0); Rec.2020 -> Rec.709 linear; identity to 0.8, then
      0.8 + 0.2 * (1 - exp(-(x - 0.8) / 0.8)); sRGB encode; 8 bit.
  T2  T1 after x16 (+4 stops): ground, glow.   T3  T1 after x1/4 (-2 stops): highlights.
  T4  T1 after x4 (+2 stops): shadows.
A float TIFF (linear master, BT.709) is shown through the same transform after BT.709 -> Rec.2020 -> Rec.709
(identity); the master's unit is taken as reference white.
"""
import pathlib
import sys

import numpy as np

M1 = 2610 / 16384
M2 = 2523 / 4096 * 128
C1 = 3424 / 4096
C2 = 2413 / 4096 * 32
C3 = 2392 / 4096 * 32
M2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]],
                        np.float32)
GAIN = {'T1': 1.0, 'T2': 16.0, 'T3': 0.25, 'T4': 4.0}


def pq_to_rel(codes, bits=10):
    e = np.clip(codes.astype(np.float32) / (2 ** bits - 1), 0, 1)
    p = np.power(e, 1 / M2)
    nits = 10000 * np.power(np.maximum(p - C1, 0) / (C2 - C3 * p), 1 / M1)
    return nits / 203.0


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def show709(lin709, t):
    x = lin709 * GAIN[t]
    x = np.where(x <= 0.8, x, 0.8 + 0.2 * (1 - np.exp(-(x - 0.8) / 0.8)))
    return (srgb(x) * 255 + 0.5).astype(np.uint8)


def region(path, x, y, s):
    p = str(path)
    if p.endswith('.npy'):
        a = np.load(p, mmap_mode='r')[y:y + s, x:x + s]
        return pq_to_rel(np.asarray(a)) @ M2020_TO_709.T
    import tifffile
    a = np.asarray(tifffile.memmap(p)[y:y + s, x:x + s]).astype(np.float32)
    if a.dtype == np.float32 and a.max() <= 1.0001 and str(p).endswith('result.tiff'):
        pass
    return a  # linear master, BT.709


def main():
    cmd = sys.argv[1]
    if cmd == 'cache':
        import imagecodecs
        a = imagecodecs.avif_decode(pathlib.Path(sys.argv[2]).read_bytes())
        np.save(sys.argv[3], a.astype(np.uint16))
        print(sys.argv[3], a.shape, a.dtype, int(a.max()))
    elif cmd == 'over':
        a = np.load(sys.argv[2], mmap_mode='r')
        t, f = sys.argv[4], int(sys.argv[5])
        h, w = a.shape[0] // f * f, a.shape[1] // f * f
        rows = []
        for y0 in range(0, h, f * 64):
            blk = pq_to_rel(np.asarray(a[y0:min(y0 + f * 64, h), :w])) @ M2020_TO_709.T
            blk = blk.reshape(blk.shape[0] // f, f, w // f, f, 3).mean((1, 3))
            rows.append(blk)
        from PIL import Image
        Image.fromarray(show709(np.concatenate(rows), t)).save(sys.argv[3])
        print(sys.argv[3], 'overview /%d' % f, t)
    elif cmd == 'crop':
        out, t = sys.argv[2], sys.argv[3]
        x, y, s, z = (int(v) for v in sys.argv[4:8])
        parts = []
        for p in sys.argv[8:]:
            # qf-review-pinned: `path@dx,dy` reads that panel at the origin plus (dx, dy) (another capture's framing)
            ox = oy = 0
            if '@' in p:
                p, o = p.rsplit('@', 1)
                ox, oy = (int(v) for v in o.split(','))
            d = show709(region(p, x + ox, y + oy, s), t)
            if z > 1:
                d = d.repeat(z, 0).repeat(z, 1)
            parts += [d, np.full((d.shape[0], 4, 3), 255, np.uint8)]
        from PIL import Image
        Image.fromarray(np.concatenate(parts[:-1], axis=1)).save(out)
        print(out, t, 'origin', x, y, 'size', s, 'zoom', z, sys.argv[8:])


if __name__ == '__main__':
    main()
