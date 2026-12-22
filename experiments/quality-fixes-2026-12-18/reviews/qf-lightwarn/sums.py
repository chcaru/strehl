"""Review of qf-lightwarn: reads the block sums dump-all.py kept, and restates the lane's reading in Python.

`load(prefix)` gives the frames' lines and an array (frames, blocks, 5): four CFA sums over black, near-clip flag.
`step(a, b)` is the lane's joint estimator; `reading(levels...)` is not used: the lane's own reading is in
`<prefix>.reading.jsonl` (its own Tracker). Used by dist.py, passes.py and plants.py.
"""
import json
import math

import numpy as np

MIN = 300.0


def load(prefix):
    lines = [json.loads(x) for x in open(prefix + '.jsonl')]
    if not lines:
        return lines, None
    n = lines[0]['cols'] * lines[0]['rows']
    a = np.fromfile(prefix + '.f32', dtype='<f4')
    return lines, a.reshape(-1, n, 5)


def step(a, b, samples=4096, detail=False):
    """The lane's step a -> b: (joint, [4 sites], pairs), logs; None under 8 pairs."""
    ok = (a[:, 4] == 0) & (b[:, 4] == 0)
    x, y = a[ok, :4].astype(np.float64), b[ok, :4].astype(np.float64)
    q = (x >= MIN * samples) & (y >= MIN * samples)
    if q.sum() < 8:
        return None
    with np.errstate(divide='ignore', invalid='ignore'):
        r = np.log(y / x)
    sites = [float(np.median(r[q[:, s], s])) if q[:, s].sum() >= 8 else None for s in range(4)]
    out = (float(np.median(r[q])), sites, int(q.sum()))
    return out + (r[q],) if detail else out


def total(a, b):
    """The whole frame's green sum ratio (log), every block, clipped ones too."""
    return math.log((b[:, 1] + b[:, 2]).astype(np.float64).sum() / (a[:, 1] + a[:, 2]).astype(np.float64).sum())


def used(lines):
    """Index of member 1 of the group the stack uses, by plane."""
    return {v['plane']: i for i, v in enumerate(lines) if v['used'] and v['member'] == 1}
