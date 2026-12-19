"""Lane qf-veil: the eye's edge profile (the qh-shadow review's veil_profile.py, unchanged in method), on a master or
on a 2-D luminance array.

    python -I veil_profile.py <master.tiff> <x0> <x1> <y0> <y1> <out.json> [label]

Per row y0..y1, luminance (BT.709 weights on the linear master) smoothed 5 px along the row; the edge is the column
of the largest 8-px rise (dark eye on the left, bright pronotum on the right) in x0..x1; profile v(d) for
d = -150..+20 px from the edge; baseline the eye's own level 100-150 px into it. Readings: the median over rows of
v(d)/baseline - 1 at d = -80 .. +8. `profile_array` runs the same on any 2-D array, with every distance scaled by
`scale` (0.5 for plane px, where 16 master px are 8 plane px).
"""
import json
import sys

import numpy as np
from scipy.ndimage import uniform_filter1d

Y = np.array([0.2126, 0.7152, 0.0722])
DS = (-80, -64, -48, -32, -24, -16, -8, -4, 0, 8)


def profile_rows(rows, x_lo, x_hi, scale=1.0):
    """rows: iterable of 1-D luminance rows covering [x_lo - 160*scale, x_hi + 30*scale). Returns profile, edges."""
    D = np.round(np.arange(-150, 21) * scale).astype(int)
    pad = int(round(160 * scale))
    smooth, rise = max(1, int(round(5 * scale))), max(1, int(round(8 * scale)))
    b0, b1 = int(round(150 * scale)), int(round(100 * scale))
    prof, edges = [], []
    for row in rows:
        s = uniform_filter1d(row, smooth)
        g = s[rise:] - s[:-rise]
        lo, hi = pad, pad + (x_hi - x_lo)
        e = lo + int(np.argmax(g[lo:hi])) + rise // 2
        base = row[e - b0:e - b1].mean()
        if not base > 0:
            continue
        prof.append(row[e + D] / base)
        edges.append(x_lo - pad + e)
    return np.array(prof), np.array(edges)


def summarise(prof, edges, label, scale=1.0):
    med = np.median(prof, 0)
    D = np.arange(-150, 21)
    q = {int(d): round(float(med[D == d][0] - 1), 3) for d in DS}
    return dict(label=label, rows=len(prof), scale=scale, edge_x_median=float(np.median(edges)),
                edge_x_p10_p90=np.percentile(edges, [10, 90]).tolist(), excess_over_baseline=q,
                profile_median=np.round(med, 4).tolist())


def profile_master(mp, x0, x1, y0, y1, label):
    import tifffile
    m = tifffile.memmap(mp)
    rows = (np.asarray(m[y, x0 - 160:x1 + 30, :3], np.float64) @ Y for y in range(y0, y1))
    prof, edges = profile_rows(rows, x0, x1)
    return summarise(prof, edges, label)


def profile_array(a, ax0, x0, x1, y0, y1, label, scale=0.5):
    """a: 2-D array whose column 0 is global column ax0; x0..x1, y0..y1 in the array's own row/column frame
    (global columns for x)."""
    pad = int(round(160 * scale))
    rows = (a[y, x0 - ax0 - pad:x1 - ax0 + int(round(30 * scale))].astype(np.float64) for y in range(y0, y1))
    prof, edges = profile_rows(rows, x0, x1, scale)
    return summarise(prof, edges, label, scale)


COMMON_DS = (-80, -64, -48, -32, -24, -16)


def common_edge(test, ref, ax0, x0, x1, y0, y1, scale=0.5, ds=COMMON_DS):
    """The common-edge measure (added by lane qf-veil-surface, 2026-12-19; the review qf-review-veil found that the
    own-edge profile above compares different places near the edge and takes its baseline inside the veil).

    test, ref: 2-D arrays on ONE grid (column 0 is global column ax0; rows y0..y1 are the arrays' own rows). ref is
    the near surface's own image where it is sharp (for the close-up's eye: the fold rebuilt from the eye's own
    frames only). The edge is found per row on REF only (veil_profile's rule: the largest rise, dark side left), and
    both arrays are read at the same columns. Reading: lift(d) = (test(d) - ref(d)) / base, base = ref's level
    100-150 master px into the dark side, median over rows, d in master px (scale = plane px per master px).
    A veil reads positive; the near surface's own frames read 0 by construction; a test whose edge moved reads the
    difference that the move makes at those places (no longer hidden by re-finding the edge). Returns a dict."""
    pad = int(round(160 * scale))
    rows = [ref[y, x0 - ax0 - pad:x1 - ax0 + int(round(30 * scale))].astype(np.float64) for y in range(y0, y1)]
    _, edges = profile_rows(rows, x0, x1, scale)
    assert len(edges) == y1 - y0, 'a reference row with no positive baseline: choose other rows'
    b0, b1 = int(round(150 * scale)), int(round(100 * scale))
    vals = []
    for y, e in zip(range(y0, y1), edges.astype(int)):
        c = e - ax0
        base = ref[y, c - b0:c - b1].astype(np.float64).mean()
        vals.append([(float(test[y, c + int(round(d * scale))]) - float(ref[y, c + int(round(d * scale))])) / base
                     for d in ds])
    med = np.median(np.array(vals), 0)
    return dict(rows=len(vals), edge_x_median=float(np.median(edges)),
                lift={int(d): round(float(v), 3) for d, v in zip(ds, med)})


if __name__ == '__main__':
    mp, x0, x1, y0, y1, outp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), \
        sys.argv[6]
    lab = sys.argv[7] if len(sys.argv) > 7 else mp
    res = profile_master(mp, x0, x1, y0, y1, lab)
    print(lab, 'edge x', res['edge_x_median'], 'excess', res['excess_over_baseline'], flush=True)
    json.dump(res, open(outp, 'w'), indent=1)
