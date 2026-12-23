"""Probe: how small the kept stack gets on disk.

    python -B pack.py <kept.bin> <number of merge px in it>

kept.bin is written by `undecided-probe ... skyline`: for each plane and level 0 to 3 a bit mask of the places
kept, then a byte each for evidence, contrast and light, then four coefficients as low and high bytes, in steps
of half the plane's own noise. Zstandard, level 3, in blocks of 4 MB (a block is what a random read would open).
"""
import sys

import numpy as np
import pyarrow as pa

raw = np.fromfile(sys.argv[1], np.uint8)
px = int(sys.argv[2])
c = pa.Codec('zstd', compression_level=3)
size = sum(len(c.compress(raw[i:i + (4 << 20)].tobytes())) for i in range(0, len(raw), 4 << 20))
rng = np.random.default_rng(1)
noise = rng.integers(0, 256, 4 << 20, dtype=np.uint8)
print('control, random bytes stay at', round(len(c.compress(noise.tobytes())) / len(noise), 3))
whole = 15.05e6                  # merge px of a picture of 9504 x 6336
print(f'{len(raw) / px:.1f} bytes a merge px plain, {size / px:.1f} packed ({size / len(raw):.2f}); '
      f'a whole picture {whole * len(raw) / px / 1e9:.2f} GB plain, {whole * size / px / 1e9:.2f} GB packed, four sites')
