"""Reviewer of restore-bright: halos round glints, restored against unrestored, on the same capture.

  python -I halo.py <restored tag> <unrestored tag> [<restored tag> <unrestored tag> ...]

For each pair (two renders of one capture, so the same pixels and the same noise): isolated glints are found on the
unrestored render's green (channel 1): local maxima of a 3 x 3 box over 0.25 of the 99.9th percentile of the subject,
at least 4 times the median of the 15 x 15 window about them, no brighter sample within 12 px, at least 64 px from
the frame edge. Up to 4000, brightest first. For each glint and each render: background = median of the annulus at
8-12 px; peak = the centre sample minus background; ring = the mean of the annulus at 2-4 px minus background (the
first lobe a sharpening filter puts beside a point), and the darkest pixel of the 2-5 px annulus minus background.
Reported per pair: medians over glints of restored over unrestored peak, ring/peak for each render, the share of
glints whose 2-5 px annulus holds a pixel below the background by more than 5 % of the peak, and the same split by
peak level (thirds). A dark halo shows as ring/peak or min/peak below the unrestored's.
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy.ndimage import maximum_filter, median_filter, uniform_filter

SCR = pathlib.Path('C:/strehl-scratch/impl/review-restore')
yy, xx = np.mgrid[-12:13, -12:13]
RR = np.hypot(yy, xx)
BG = (RR >= 8) & (RR <= 12)
RING = (RR >= 2) & (RR <= 4)
NEAR = (RR >= 2) & (RR <= 5)


def green(tag):
    m = tifffile.imread(str(SCR / 'out' / tag / 'master.tiff'), maxworkers=4)
    return np.ascontiguousarray(m[..., 1], dtype=np.float32)


def glints(g):
    sm = uniform_filter(g, 3)
    subj = g[g > np.percentile(g, 50)]
    lvl = 0.25 * np.percentile(subj, 99.9)
    mx = maximum_filter(sm, 25)
    cand = np.argwhere((sm == mx) & (sm > lvl))
    h, w = g.shape
    cand = cand[(cand[:, 0] > 64) & (cand[:, 0] < h - 64) & (cand[:, 1] > 64) & (cand[:, 1] < w - 64)]
    keep = []
    for y, x in cand:
        win = g[y - 7:y + 8, x - 7:x + 8]
        if sm[y, x] >= 4 * np.median(win):
            keep.append((float(sm[y, x]), y, x))
    keep.sort(reverse=True)
    return [(y, x) for _, y, x in keep[:4000]]


def measure(g, pts):
    out = []
    for y, x in pts:
        win = g[y - 12:y + 13, x - 12:x + 13]
        bg = float(np.median(win[BG]))
        peak = float(win[12, 12] - bg)
        ring = float(win[RING].mean() - bg)
        mn = float(win[NEAR].min() - bg)
        out.append((peak, ring, mn))
    return np.array(out)


def main(*tags):
    for i in range(0, len(tags), 2):
        tr, tu = tags[i], tags[i + 1]
        gu = green(tu)
        pts = glints(gu)
        mu = measure(gu, pts)
        del gu
        gr = green(tr)
        mr = measure(gr, pts)
        del gr
        ok = mu[:, 0] > 0
        mu, mr = mu[ok], mr[ok]
        print('== %s over %s: %d glints' % (tr, tu, len(mu)))
        thirds = np.quantile(mu[:, 0], [0, 1 / 3, 2 / 3, 1])
        for lo, hi, label in [(thirds[0], thirds[3] + 1, 'all'), (thirds[0], thirds[1], 'dim third'),
                              (thirds[1], thirds[2], 'mid third'), (thirds[2], thirds[3] + 1, 'bright third')]:
            s = (mu[:, 0] >= lo) & (mu[:, 0] < hi)
            pr = np.median(mr[s, 0] / mu[s, 0])
            ru = np.median(mu[s, 1] / mu[s, 0])
            rr = np.median(mr[s, 1] / mu[s, 0])
            dark_u = np.mean(mu[s, 2] < -0.05 * mu[s, 0])
            dark_r = np.mean(mr[s, 2] < -0.05 * mu[s, 0])
            mnu = np.median(mu[s, 2] / mu[s, 0])
            mnr = np.median(mr[s, 2] / mu[s, 0])
            print('  %-12s n %4d  peak restored/unrestored %.3f  ring/peak %.3f -> %.3f  min/peak %.3f -> %.3f  '
                  'dark halo share %.3f -> %.3f' % (label, s.sum(), pr, ru, rr, mnu, mnr, dark_u, dark_r))


if __name__ == '__main__':
    main(*sys.argv[1:])
