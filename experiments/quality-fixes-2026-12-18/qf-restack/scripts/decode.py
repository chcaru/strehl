"""qf-restack: decode an AVIF's PQ codes into a .npy (uint16, H x W x 3), printing size and SHA-256.

    python -I decode.py <in.avif> <out.npy> [<in.avif> <out.npy> ...]
"""
import hashlib
import pathlib
import sys

import imagecodecs
import numpy as np

args = sys.argv[1:]
for src, dst in zip(args[::2], args[1::2]):
    raw = pathlib.Path(src).read_bytes()
    a = imagecodecs.avif_decode(raw)
    np.save(dst, a.astype(np.uint16))
    print('%s bytes %d sha256 %s -> %s %s max %d' % (src, len(raw), hashlib.sha256(raw).hexdigest(), dst, a.shape,
                                                       int(a.max())), flush=True)
