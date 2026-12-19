"""qf-restack: the facts of AVIF files that say whether two were made alike: size, SHA-256, decoded dimensions,
the `colr` nclx box (primaries, transfer, matrix, full range), `pixi` bits per channel, the count of images
(a gain map adds one), whether Exif/XMP metadata are present, and black pits (the review's pits.py counter).

    python -I avifinfo.py <a.avif> [...]
"""
import hashlib
import pathlib
import struct
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv import pq_to_rel  # noqa: E402


def count(rel):
    # The review's pits.py rule, restated (importing pits.py would run its command line).
    from scipy import ndimage as ndi
    mx = rel.max(-1)
    dark, bright = mx < 0.002, mx > 0.25
    lab, n = ndi.label(dark, structure=np.ones((3, 3)))
    if n == 0:
        return 0, 0, 0
    sizes = ndi.sum(np.ones_like(mx), lab, index=np.arange(1, n + 1))
    found = px = largest = 0
    for k, sl in enumerate(ndi.find_objects(lab), start=1):
        s = int(sizes[k - 1])
        if s > 400:
            continue
        y0, y1 = max(sl[0].start - 1, 0), min(sl[0].stop + 1, mx.shape[0])
        x0, x1 = max(sl[1].start - 1, 0), min(sl[1].stop + 1, mx.shape[1])
        sub = lab[y0:y1, x0:x1] == k
        ring = ndi.binary_dilation(sub, structure=np.ones((3, 3))) & ~sub
        if ring.sum() and bright[y0:y1, x0:x1][ring].all():
            found, px, largest = found + 1, px + s, max(largest, s)
    return found, px, largest


def boxes(raw):
    out = {}
    i = raw.find(b'colr')
    if i > 0 and raw[i + 4:i + 8] == b'nclx':
        p, t, m = struct.unpack('>HHH', raw[i + 8:i + 14])
        out['nclx'] = (p, t, m, raw[i + 14] >> 7)
    i = raw.find(b'pixi')
    if i > 0:
        n = raw[i + 8]
        out['pixi'] = tuple(raw[i + 9:i + 9 + n])
    out['items_av01'] = raw.count(b'av01')
    out['exif'] = b'Exif' in raw[:65536] or raw.count(b'Exif') > 0
    out['xmp'] = b'mime' in raw[:65536] and b'xmp' in raw.lower()[:200000]
    out['tmap'] = b'tmap' in raw[:65536]
    return out


for p in sys.argv[1:]:
    raw = pathlib.Path(p).read_bytes()
    a = imagecodecs.avif_decode(raw)
    tot = [0, 0]
    for y in range(0, a.shape[0], 1024):
        f, px, lg = count(pq_to_rel(np.asarray(a[max(y - 8, 0):y + 1024 + 8])))
        tot[0] += f
        tot[1] += px
    print('%s | bytes %d | sha256 %s | %dx%d max code %d | %s | pits %d (%d px)' % (
        pathlib.Path(p).name, len(raw), hashlib.sha256(raw).hexdigest(), a.shape[1], a.shape[0], int(a.max()),
        boxes(raw), tot[0], tot[1]), flush=True)
