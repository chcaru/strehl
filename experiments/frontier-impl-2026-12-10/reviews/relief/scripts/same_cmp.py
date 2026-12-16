"""Compare same_desk.py's files between sessions: bytes, then decoded pixels where bytes differ.

  python same_cmp.py <work>
"""
import hashlib
import json
import sys
from pathlib import Path

import imagecodecs
import numpy as np
import tifffile

work = Path(sys.argv[1])
files = work / 'files'


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pixels(p):
    s = p.suffix.lower()
    if s in ('.tif', '.tiff'):
        return tifffile.imread(p)
    b = p.read_bytes()
    if s == '.avif':
        return imagecodecs.avif_decode(b)
    if s == '.png':
        return imagecodecs.png_decode(b)
    if s == '.jpg':
        return imagecodecs.jpeg8_decode(b)
    return None


def first_diff(a, b):
    n = min(len(a), len(b))
    x = np.frombuffer(a[:n], np.uint8) != np.frombuffer(b[:n], np.uint8)
    idx = np.nonzero(x)[0]
    return (int(idx[0]), int(idx[-1]), int(len(idx))) if len(idx) else (None, None, 0)


ref = files / 'c14'
out = {}
for other in ('new', 'new-relief0'):
    rows = {}
    for p in sorted(ref.iterdir()):
        q = files / other / p.name.replace('c14', other)
        if not q.exists():
            # Ticked files carry no session label; match by name.
            q = files / other / p.name
        if not q.exists():
            rows[p.name] = 'missing in ' + other
            continue
        a, b = p.read_bytes(), q.read_bytes()
        if a == b:
            rows[p.name] = 'identical bytes'
            continue
        r = {'bytes': [len(a), len(b)], 'first_last_count_diff_bytes': first_diff(a, b)}
        try:
            pa, pb = pixels(p), pixels(q)
            if pa is not None:
                r['pixels_identical'] = bool(pa.shape == pb.shape and np.array_equal(pa, pb))
                if not r['pixels_identical'] and pa.shape == pb.shape:
                    d = np.abs(pa.astype(np.int64) - pb.astype(np.int64))
                    r['pixels_max_abs_diff'] = int(d.max())
                    r['pixels_differing'] = int((d > 0).any(-1).sum()) if d.ndim == 3 else int((d > 0).sum())
        except Exception as e:  # noqa: BLE001
            r['decode_error'] = repr(e)
        # The text that differs, when the difference is small (metadata).
        lo, hi, _ = r['first_last_count_diff_bytes']
        if lo is not None and hi - lo < 400:
            r['a_text'] = a[max(0, lo - 40):hi + 40].decode('latin1')
            r['b_text'] = b[max(0, lo - 40):hi + 40].decode('latin1')
        rows[p.name] = r
    out[other] = rows
print(json.dumps(out, indent=1))
(work / 'compare.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
