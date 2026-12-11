"""Before against after for one stack and fold: decoded pixels of the master and the photograph, every other file.

    python -I compare.py <before arm dir> <after arm dir>

Master: decoded arrays equal or not (rule 50: pixels, not file hashes; the TIFF Software tag carries the build).
Photograph (result.tiff): the changed pixels, and whether each is of D1's kind. D1 changes the develop's norm from
luma709(v) to max(luma709(v), 0.0722 * max channel) and the gamut map's grey target the same way only when a
channel is negative; for a colour with no negative channel both are the old expression bit for bit (d1.md). So a
pixel D1 can change has a negative channel in the master AND luma709 < 0.0722 * its largest channel (`D1-eligible`).
Any changed pixel outside that set is a failure. The develop here has no matrix (the --srgb master is the develop's
input; checked by `matrix` lines in the log being absent is not attempted: the predicate is evaluated on the
master as written). Other files: SHA-256 of every file present in both, and the files present in one only.
Prints one JSON document.
"""
import hashlib
import json
import pathlib
import sys

import numpy as np
import tifffile

a, b = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


rep = {'before': str(a), 'after': str(b)}
ma = tifffile.imread(a / 'master.tiff')
mb = tifffile.imread(b / 'master.tiff')
rep['master'] = {'shape': list(ma.shape), 'dtype': str(ma.dtype), 'pixels_equal': bool(np.array_equal(ma, mb)),
                 'sha_before': sha(a / 'master.tiff'), 'sha_after': sha(b / 'master.tiff')}
del mb
ra = tifffile.imread(a / 'result.tiff')
rb = tifffile.imread(b / 'result.tiff')
r = {'shape': list(ra.shape), 'dtype': str(ra.dtype)}
changed = np.any(ra != rb, axis=-1)
n = int(changed.sum())
r['changed'] = n
r['pixels'] = int(changed.size)
m = ma[..., :3].astype(np.float32)
neg = np.any(m < 0, axis=-1)
luma = (np.float32(0.2126) * m[..., 0] + np.float32(0.7152) * m[..., 1] + np.float32(0.0722) * m[..., 2])
hi = m.max(axis=-1)
eligible = neg & (luma < np.float32(0.0722) * hi)
r['master_negative_channel'] = int(neg.sum())
r['d1_eligible'] = int(eligible.sum())
r['changed_outside_d1_eligible'] = int((changed & ~eligible).sum())
r['changed_without_negative_channel'] = int((changed & ~neg).sum())
if n:
    d = np.abs(ra.astype(np.int64) - rb.astype(np.int64)).max(axis=-1)[changed]
    r['largest_channel_change'] = int(d.max())
    r['median_channel_change'] = int(np.median(d))
    lc = luma[changed]
    r['changed_luma_le_0'] = int((lc <= 0).sum())
    r['changed_luma_gt_0'] = int((lc > 0).sum())
    r['changed_positive_max_channel'] = int((hi[changed] > 0).sum())
    black_a = np.all(ra == 0, axis=-1)
    black_b = np.all(rb == 0, axis=-1)
    r['changed_black_before'] = int((black_a & changed).sum())
    r['changed_black_after'] = int((black_b & changed).sum())
    r['black_before_total'] = int(black_a.sum())
    r['black_after_total'] = int(black_b.sum())
    # Brighter or darker after: the sum of channels.
    sa = ra.astype(np.int64).sum(axis=-1)[changed]
    sb = rb.astype(np.int64).sum(axis=-1)[changed]
    r['changed_brighter_after'] = int((sb > sa).sum())
    r['changed_darker_after'] = int((sb < sa).sum())
    # The two kinds of D1 change: a hole (luminance <= 0, the old norm gave no light) and a colour of positive
    # luminance below blue's weight times its largest channel (the norm floor raises the norm: a smaller gain).
    dall = np.abs(ra.astype(np.int64) - rb.astype(np.int64)).max(axis=-1)
    for name, sel in (('luma_le_0', changed & (luma <= 0)), ('luma_gt_0', changed & (luma > 0))):
        if sel.any():
            dd = dall[sel]
            s_a = ra.astype(np.int64).sum(axis=-1)[sel]
            s_b = rb.astype(np.int64).sum(axis=-1)[sel]
            r['kind_' + name] = {
                'count': int(sel.sum()), 'max_change': int(dd.max()), 'median_change': int(np.median(dd)),
                'p99_change': int(np.percentile(dd, 99)), 'over_4_codes': int((dd > 4).sum()),
                'over_256_codes': int((dd > 256).sum()), 'brighter': int((s_b > s_a).sum()),
                'darker': int((s_b < s_a).sum()), 'black_before': int(np.all(ra[sel] == 0, axis=-1).sum()),
                'black_after': int(np.all(rb[sel] == 0, axis=-1).sum())}
    del dall
    ys, xs = np.nonzero(changed)
    r['changed_box'] = [int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())]
    # Eligible pixels that did not change: why (both black in the result, or not).
    still = eligible & ~changed
    r['eligible_unchanged'] = int(still.sum())
    r['eligible_unchanged_black_both'] = int((still & black_a & black_b).sum())
    r['eligible_unchanged_no_positive_channel'] = int((still & (hi <= 0)).sum())
rep['result'] = r
del ra, rb, ma, m
files = {}
names_a = {str(p.relative_to(a)).replace('\\', '/') for p in a.rglob('*') if p.is_file()}
names_b = {str(p.relative_to(b)).replace('\\', '/') for p in b.rglob('*') if p.is_file()}
skip = {'log.txt', 'run.json', 'listing-before.txt', 'listing-after.txt'}
for name in sorted((names_a & names_b) - skip):
    files[name] = 'equal' if sha(a / name) == sha(b / name) else 'differs'
rep['files_common'] = files
rep['only_before'] = {n: (a / n).stat().st_size for n in sorted(names_a - names_b)}
rep['only_after'] = {n: (b / n).stat().st_size for n in sorted(names_b - names_a)}
print(json.dumps(rep, indent=1))
