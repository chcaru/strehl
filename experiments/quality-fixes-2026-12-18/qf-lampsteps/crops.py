"""qf-lampsteps: native crops of HDR AVIF exports side by side, through one fixed display transform.

    python -I crops.py <spec file> <out dir>

Spec lines (`#` starts a comment):
    decode <in.avif> <out.npy>
    crop <name> <T> <x> <y> <s> <z> <a.npy> <b.npy> [...]

The transforms are qf-restack's review transforms (`qf-restack/scripts/rv.py`), restated: T1 PQ to nits / 203
(reference white 1.0), Rec.2020 to Rec.709 linear, identity to 0.8 then a soft knee, sRGB, 8 bit; T2 +4 stops,
T3 -2 stops, T4 +2 stops. Crops are s x s native pixels at (x, y), enlarged by an integer nearest-neighbour
factor z, panels left to right in the order given, 6 px white gaps. Every panel of a file uses one transform.
"""
import hashlib
import pathlib
import sys

import numpy as np
from PIL import Image

M1 = 2610 / 16384
M2 = 2523 / 4096 * 128
C1 = 3424 / 4096
C2 = 2413 / 4096 * 32
C3 = 2392 / 4096 * 32
M2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]],
                        np.float32)
GAIN = {'T1': 1.0, 'T2': 16.0, 'T3': 0.25, 'T4': 4.0}
GAP = 6


def pq_to_rel(codes, bits=10):
    e = np.clip(codes.astype(np.float32) / (2 ** bits - 1), 0, 1)
    p = np.power(e, 1 / M2)
    return 10000 * np.power(np.maximum(p - C1, 0) / (C2 - C3 * p), 1 / M1) / 203.0


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def show709(lin709, t):
    x = lin709 * GAIN[t]
    x = np.where(x <= 0.8, x, 0.8 + 0.2 * (1 - np.exp(-(x - 0.8) / 0.8)))
    return (srgb(x) * 255 + 0.5).astype(np.uint8)


def main():
    out = pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for line in open(sys.argv[1], encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        w = line.split()
        if w[0] == 'decode':
            import imagecodecs
            raw = pathlib.Path(w[1]).read_bytes()
            a = imagecodecs.avif_decode(raw)
            np.save(w[2], a.astype(np.uint16))
            print('decode %s sha256 %s -> %s %s' % (w[1], hashlib.sha256(raw).hexdigest()[:16], w[2], a.shape),
                  flush=True)
            continue
        name, t = w[1], w[2]
        x, y, s, z = (int(v) for v in w[3:7])
        panels = []
        for p in w[7:]:
            a = np.load(p, mmap_mode='r')[y:y + s, x:x + s]
            d = show709(pq_to_rel(np.asarray(a)) @ M2020_TO_709.T, t)
            if z > 1:
                d = d.repeat(z, 0).repeat(z, 1)
            panels += [d, np.full((d.shape[0], GAP, 3), 255, np.uint8)]
        fn = '%s-%d-%d-%d-%sz%d.png' % (name, x, y, s, t, z)
        Image.fromarray(np.concatenate(panels[:-1], axis=1)).save(out / fn, optimize=True)
        print(fn, w[7:], flush=True)


if __name__ == '__main__':
    main()
