"""Lane qf-huekeep: decode an HDR AVIF (Rec.2020 PQ) to Rec.2020 light in nits.

usage (module): from decode import light_of; L = light_of(path)  # (H, W, 3) float32 nits
Also: codes_of(path) -> the decoded 10-bit RGB codes (H, W, 3) uint16 (libavif through imagecodecs,
which applies the file's nclx matrix and range).
"""
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from hk import pq_inv  # noqa: E402


def codes_of(path):
    a = imagecodecs.avif_decode(open(path, 'rb').read())
    assert a.dtype == np.uint16 and a.ndim == 3 and a.shape[2] == 3, (a.dtype, a.shape)
    return a


def light_of(path):
    a = codes_of(path).astype(np.float32) / 1023.0
    return pq_inv(a).astype(np.float32)


if __name__ == '__main__':
    for p in sys.argv[1:]:
        c = codes_of(p)
        print(p, c.shape, c.dtype, int(c.max()))
