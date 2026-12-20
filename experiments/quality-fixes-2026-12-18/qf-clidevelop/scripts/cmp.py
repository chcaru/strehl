"""qf-clidevelop: compare two image files made from the same inputs, A (the desktop) and B (the command line).

    python -I cmp.py <a> <b> [<a> <b> ...]

For each pair: bytes and SHA-256; decoded pixels (imagecodecs; AVIF codes, PNG/TIFF samples) as shape, number of
differing samples and pixels, the largest absolute difference and the box holding the differences; the tags
ExifTool reads (run as a program, never its source), excluding the file system's own entries, as a list of the
tags that differ with both values. Text in tags is printed as it is in the file.
"""
import hashlib
import json
import pathlib
import subprocess
import sys

import imagecodecs
import numpy as np

SKIP = ('System:', 'ExifTool:')


def decode(path):
    raw = pathlib.Path(path).read_bytes()
    suffix = pathlib.Path(path).suffix.lower()
    if suffix == '.avif':
        return imagecodecs.avif_decode(raw)
    if suffix == '.png':
        return imagecodecs.png_decode(raw)
    if suffix in ('.tif', '.tiff'):
        return imagecodecs.tiff_decode(raw)
    raise SystemExit('unknown format %s' % path)


def tags(path):
    r = subprocess.run(['exiftool', '-j', '-G1', '-a', '-s', '-n', str(path)], capture_output=True, text=True,
                       encoding='utf-8')
    d = json.loads(r.stdout)[0]
    return {k: v for k, v in d.items() if not k.startswith(SKIP) and k != 'SourceFile'}


def compare(a, b):
    out = {'a': str(a), 'b': str(b)}
    for k, p in (('a', a), ('b', b)):
        raw = pathlib.Path(p).read_bytes()
        out[k + '_bytes'] = len(raw)
        out[k + '_sha256'] = hashlib.sha256(raw).hexdigest()
    out['bytes_equal'] = out['a_sha256'] == out['b_sha256']
    x, y = decode(a), decode(b)
    out['shape'] = [list(x.shape), list(y.shape)]
    if x.shape == y.shape:
        d = np.abs(x.astype(np.int64) - y.astype(np.int64))
        diff = d > 0
        px = diff.any(-1) if d.ndim == 3 else diff
        out['samples_differing'] = int(diff.sum())
        out['pixels_differing'] = int(px.sum())
        out['max_abs_diff'] = int(d.max())
        out['mean_abs_diff'] = float(d.mean())
        if px.any():
            ys, xs = np.nonzero(px)
            out['diff_box_xywh'] = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1),
                                    int(ys.max() - ys.min() + 1)]
    ta, tb = tags(a), tags(b)
    out['tags_differing'] = {k: [ta.get(k), tb.get(k)] for k in sorted(set(ta) | set(tb)) if ta.get(k) != tb.get(k)}
    out['tags_count'] = [len(ta), len(tb)]
    return out


args = sys.argv[1:]
for a, b in zip(args[::2], args[1::2]):
    print(json.dumps(compare(a, b), indent=1), flush=True)
