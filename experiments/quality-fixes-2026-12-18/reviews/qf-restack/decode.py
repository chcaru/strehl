"""Review qf-restack: decode the published and the fresh HDR files once into PQ code arrays (.npy, uint16,
H x W x 3, Rec.2020 PQ, 10 bit), read only from their places. Prints shape, max and SHA-256 of each input.

    python -I decode.py <out dir>
"""
import hashlib
import pathlib
import sys

import imagecodecs
import numpy as np

PUB = pathlib.Path(r'D:\edited\macro\insects')
NEW = pathlib.Path(r'C:\strehl-scratch\impl\restack')
FILES = {
    'pub-ggs': PUB / 'green-gold-scarab-result-HDR.avif',
    'pub-gs': PUB / 'green-scarab-result-HDR-2.avif',
    'pub-gw': PUB / 'glitter-weevil-result-HDR (3).avif',
    'pub-dfly': PUB / 'dragonfly-result-HDR.avif',
    'pub-bfly': PUB / 'butterfly-result-HDR-2.avif',
    'c20-ggs': NEW / 'green-gold-scarab' / 'green-gold-scarab-result-HDR-c20.avif',
    'c20-ggs-ladder': NEW / 'green-gold-scarab' / 'ladder' / 'green-gold-scarab-ladder-result-HDR-c20.avif',
    'c20-gs': NEW / 'green-scarab' / 'green-scarab-result-HDR-2-c20.avif',
    'c20-gw': NEW / 'glitter-weevil' / 'glitter-weevil-result-HDR-3-c20.avif',
    'c20-dfly': NEW / 'dragonfly' / 'dragonfly-result-HDR-c20.avif',
    'c20-bfly': NEW / 'butterfly' / 'butterfly-result-HDR-2-c20.avif',
}

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for tag, p in FILES.items():
    dst = out / (tag + '.npy')
    raw = p.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:16]
    if dst.exists():
        print(tag, 'kept', dst, 'input sha256', digest, flush=True)
        continue
    a = imagecodecs.avif_decode(raw)
    np.save(dst, a.astype(np.uint16))
    print(tag, p.name, a.shape, a.dtype, int(a.max()), 'sha256', digest, flush=True)
