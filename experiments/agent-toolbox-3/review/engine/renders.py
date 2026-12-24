"""The whole renders of this lane against each other and against the designer's: hashes, and values that differ.
    python -B renders.py"""
import json
import pathlib

import numpy as np
import tifffile

G = pathlib.Path('G:/strehl-work/tb3-review-engine')
for p in sorted((G / 'work').glob('*/result.json')):
    r = json.loads(p.read_text())
    print('%-16s %-10s %s exit %s master %s' % (r['tag'], r['exe'], r['exe_sha'][:8], r['exit'], (r['master'] or '-')[:16]))


def against(a, b, factor=1.0):
    A, B = (tifffile.memmap(str(G / 'out' / t / 'master.tiff'), mode='r') for t in (a, b))
    n = bad = 0
    worst, sample = 0.0, []
    for y in range(0, A.shape[0], 256):
        u, v = np.asarray(A[y:y + 256], 'f8'), factor * np.asarray(B[y:y + 256], 'f8')
        d = np.abs(u - v) / np.maximum(np.abs(v), 1e-4)
        n, bad, worst = n + d.size, bad + int((u != v).sum()), max(worst, float(d.max()))
        sample.append(d[::8, ::8].ravel())
    s = np.concatenate(sample)
    print('%s against %g x %s: %d of %d values differ (%.2f %%); relative: median %.3g, 99th %.3g, worst %.3g' % (
        a, factor, b, bad, n, 100 * bad / n, np.median(s), np.percentile(s, 99), worst))


for a, b, f in (('off-three', 'off-unpatched', 1), ('off-broken', 'off-unpatched', 1), ('off-all2', 'off-unpatched', 2), ('off-all2', 'off-unpatched', 1)):
    if all((G / 'out' / t / 'master.tiff').exists() for t in (a, b)):
        against(a, b, f)
