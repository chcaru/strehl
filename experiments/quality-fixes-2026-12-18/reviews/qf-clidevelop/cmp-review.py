"""Review of qf-clidevelop: compare pairs of image files in bytes, decoded pixels and tags.

    python -I cmp-review.py <out.json> <a> <b> [<a> <b> ...]

The lane's cmp.py restated (imagecodecs decode; ExifTool run as a program, never its source), with two
changes: the text of Artist, Copyright and ImageDescription tags is never written, only whether it is equal;
and a TIFF's ImageDescription (the embedded recipe of the old command-line path) is reported by length.
Control: the first pair given should be a file against itself (0 everywhere).
"""
import hashlib
import json
import pathlib
import subprocess
import sys

import imagecodecs
import numpy as np

SKIP = ('System:', 'ExifTool:')
PRIVATE = ('Artist', 'Copyright', 'ImageDescription', 'Creator', 'Rights', 'Description')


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


def shown(key, value):
    if value is not None and key.split(':')[-1] in PRIVATE:
        return '<text of %d characters>' % len(str(value))
    return value


def compare(a, b):
    out = {'a': str(a), 'b': str(b)}
    for k, p in (('a', a), ('b', b)):
        raw = pathlib.Path(p).read_bytes()
        out[k + '_bytes'] = len(raw)
        out[k + '_sha256'] = hashlib.sha256(raw).hexdigest()
    out['bytes_equal'] = out['a_sha256'] == out['b_sha256']
    x, y = decode(a), decode(b)
    out['shape'] = [list(x.shape), list(y.shape)]
    out['dtype'] = [str(x.dtype), str(y.dtype)]
    if x.shape == y.shape:
        d = np.abs(x.astype(np.int64) - y.astype(np.int64))
        diff = d > 0
        px = diff.any(-1) if d.ndim == 3 else diff
        out['samples_differing'] = int(diff.sum())
        out['pixels_differing'] = int(px.sum())
        out['max_abs_diff'] = int(d.max())
        if px.any():
            ys, xs = np.nonzero(px)
            out['diff_box_xywh'] = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1),
                                    int(ys.max() - ys.min() + 1)]
    ta, tb = tags(a), tags(b)
    out['tags_differing'] = {k: [shown(k, ta.get(k)), shown(k, tb.get(k))] for k in sorted(set(ta) | set(tb))
                             if ta.get(k) != tb.get(k)}
    out['private_tags_equal'] = {k: ta.get(k) == tb.get(k) for k in sorted(set(ta) | set(tb))
                                 if k.split(':')[-1] in PRIVATE}
    out['tags_count'] = [len(ta), len(tb)]
    return out


res = []
args = sys.argv[2:]
for a, b in zip(args[::2], args[1::2]):
    r = compare(a, b)
    res.append(r)
    print(json.dumps({k: r[k] for k in ('a', 'b', 'bytes_equal') if k in r} |
                     {k: r.get(k) for k in ('pixels_differing', 'max_abs_diff', 'tags_differing')}), flush=True)
pathlib.Path(sys.argv[1]).write_text(json.dumps(res, indent=1), encoding='utf-8')
