"""Review qf-restack, the replacement: decode HDR files to PQ code arrays (.npy), read only.

    python -I decode2.py <out dir> <tag>=<file.avif> [...]
"""
import hashlib
import pathlib
import sys

import imagecodecs
import numpy as np

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for arg in sys.argv[2:]:
    tag, path = arg.split('=', 1)
    raw = pathlib.Path(path).read_bytes()
    a = imagecodecs.avif_decode(raw)
    np.save(out / (tag + '.npy'), a.astype(np.uint16))
    print(tag, pathlib.Path(path).name, a.shape, int(a.max()), 'sha256', hashlib.sha256(raw).hexdigest()[:16])
