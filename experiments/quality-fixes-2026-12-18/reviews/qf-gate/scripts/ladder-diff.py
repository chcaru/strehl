"""Reviewer qf-review-gate, follow-up 2: where two masters of one capture differ.

    python -I ladder-diff.py <off master.tiff> <on master.tiff>

Per 64 px block of the whole frame: the mean absolute difference of the Rec. 709 luminance, relative to the off
master's block mean (floor 0.005), and the largest absolute pixel difference relative to the same. Prints the share
of blocks and pixels that differ at all, percentiles of the block difference, and the 12 blocks that differ most
(x, y of the top-left corner, block mean, mean and largest relative difference), plus the same for each colour's
ratio to luminance (a colour change).
"""
import sys

import numpy as np
import tifffile

B = 64


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def main(p_off, p_on):
    a = tifffile.memmap(p_off, mode='r')
    b = tifffile.memmap(p_on, mode='r')
    H, W, _ = a.shape
    rows = []
    differ_px = 0
    for y in range(0, H - B + 1, B):
        sa = np.asarray(a[y:y + B], dtype=np.float64)
        sb = np.asarray(b[y:y + B], dtype=np.float64)
        differ_px += int(np.any(sa != sb, axis=2).sum())
        la, lb = lum(sa), lum(sb)
        w = (W // B) * B
        la = la[:, :w].reshape(B, W // B, B).transpose(1, 0, 2)
        lb = lb[:, :w].reshape(B, W // B, B).transpose(1, 0, 2)
        ca = sa[:, :w].reshape(B, W // B, B, 3).transpose(1, 0, 2, 3)
        cb = sb[:, :w].reshape(B, W // B, B, 3).transpose(1, 0, 2, 3)
        for i in range(W // B):
            m = la[i].mean()
            d = np.abs(lb[i] - la[i])
            den = max(m, 0.005)
            col = [abs(cb[i][..., c].sum() / max(lb[i].sum(), 1e-9) - ca[i][..., c].sum() / max(la[i].sum(), 1e-9))
                   / max(ca[i][..., c].sum() / max(la[i].sum(), 1e-9), 1e-6) for c in (0, 2)]
            rows.append((d.mean() / den, d.max() / den, m, i * B, y, col[0], col[1]))
    r = np.array([x[0] for x in rows])
    print('frame %d x %d; pixels that differ %.2f %%; blocks %d, differing %d' % (
        W, H, 100 * differ_px / (W * H), len(rows), int((r > 0).sum())))
    print('block mean |dL| / L: p50 %.5f p90 %.5f p99 %.5f max %.5f' % tuple(np.percentile(r, [50, 90, 99, 100])))
    print('top blocks by mean |dL| / L (x, y, mean L, mean rel, max rel, R/L change, B/L change):')
    for x in sorted(rows, reverse=True)[:12]:
        print('  x %5d y %5d L %.4f mean %.4f max %.3f R %.4f B %.4f' % (x[3], x[4], x[2], x[0], x[1], x[5], x[6]))
    print('top blocks by colour change (R/L or B/L), mean L > 0.02:')
    for x in sorted([x for x in rows if x[2] > 0.02], key=lambda t: -max(t[5], t[6]))[:8]:
        print('  x %5d y %5d L %.4f mean %.4f max %.3f R %.4f B %.4f' % (x[3], x[4], x[2], x[0], x[1], x[5], x[6]))


if __name__ == '__main__':
    main(*sys.argv[1:])
