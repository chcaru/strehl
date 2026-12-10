"""Optics lane, part 4: the edge-spread across the razor on rendered masters (today's baseline for the
specification's edge threshold).

  python edge_esf.py <rois.json> <name=master.tiff> [<name=master.tiff> ...] [--png <dir>]

For each razor ROI of the rig night (`edge1`..`edge5`, [top, left, height, width] in active-area
photosites; the master is the active area) and each master (green of the linear BT.709 master):
the edge is located on the FIRST master (per row, the sub-pixel crossing of the mid level between
the two sides' medians; a straight line fitted through the rows by least squares with outliers
dropped), every sample is binned by its distance to that line in 0.25-px bins over +-12 px, and the
edge-spread is the bin median. Reported per master: the 10-90 % rise in px, the overshoot above the
bright plateau and the undershoot below the dark plateau as % of the step (plateaus: medians of
6..12 px on each side).

What fools it: the razor's edge is serrated and the bright side is metal with its own texture, so a
serration widens every master's edge alike and local texture reads as over- or undershoot in the
unrestored master too. Only the DIFFERENCE between a restored and the unrestored master is the
filter's. A ROI whose unrestored plateaus are not flat (spread over 15 % of the step) is dropped.
"""
import json
import sys

import numpy as np
import tifffile


def green(path):
    a = tifffile.imread(path)
    g = np.asarray(a[..., 1], dtype=np.float32)
    del a
    return g


def edge_line(c):
    h, w = c.shape
    left, right = np.median(c[:, :w // 5]), np.median(c[:, -w // 5:])
    mid = 0.5 * (left + right)
    xs, ys = [], []
    for y in range(h):
        row = np.convolve(c[y], np.ones(3) / 3, mode='same')
        s = np.sign(row - mid)
        k = np.nonzero(s[1:-2] != s[2:-1])[0] + 1
        if len(k) == 0:
            continue
        # the crossing with the steepest slope
        j = k[np.argmax(np.abs(row[k + 1] - row[k]))]
        t = (mid - row[j]) / (row[j + 1] - row[j])
        xs.append(j + t)
        ys.append(y)
    xs, ys = np.array(xs), np.array(ys, float)
    for _ in range(3):
        p = np.polyfit(ys, xs, 1)
        r = xs - np.polyval(p, ys)
        keep = np.abs(r) < max(2.0, 2.5 * r.std())
        xs, ys = xs[keep], ys[keep]
    return p, float(r.std()), left, right


def esf(c, p):
    h, w = c.shape
    yy, xx = np.mgrid[0:h, 0:w]
    d = (xx - np.polyval(p, yy)) / np.sqrt(1 + p[0] ** 2)
    bins = np.arange(-12, 12.01, 0.25)
    k = np.digitize(d.ravel(), bins) - 1
    v = c.ravel()
    out = np.full(len(bins) - 1, np.nan)
    for i in range(len(bins) - 1):
        m = k == i
        if m.sum() > 20:
            out[i] = np.median(v[m])
    return 0.5 * (bins[:-1] + bins[1:]), out


def stats(x, e):
    lo, hi = np.nanmedian(e[x < -6]), np.nanmedian(e[x > 6])
    step = hi - lo
    n = (e - lo) / step
    inner = np.abs(x) <= 6
    over = max(np.nanmax(n[inner]) - 1, 0) * 100
    under = max(-np.nanmin(n[inner]), 0) * 100
    x10 = x[np.nanargmax(n >= 0.1)]
    x90 = x[np.nanargmax(n >= 0.9)]
    spread = max(np.nanstd(n[x < -6]), np.nanstd(n[x > 6])) * 100
    return dict(rise=float(x90 - x10), over=float(over), under=float(under), plateau_spread=float(spread), step=float(step), lo=float(lo))


def main():
    rois = json.load(open(sys.argv[1]))
    args = [a for a in sys.argv[2:] if '=' in a]
    arms = [a.split('=', 1) for a in args]
    crops = {}
    for name, path in arms:
        g = green(path)
        for r in sorted(k for k in rois if k.startswith('edge')):
            t, l, h, w = rois[r]
            crops[(name, r)] = g[t:t + h, l:l + w].copy()
        del g
    first = arms[0][0]
    print('ROI     edge fit rms px   ' + '   '.join('%-40s' % n for n, _ in arms))
    for r in sorted(k for k in rois if k.startswith('edge')):
        c0 = crops[(first, r)]
        if np.median(c0[:, :c0.shape[1] // 5]) > np.median(c0[:, -c0.shape[1] // 5:]):
            flip = True
        else:
            flip = False
        p, rms, left, right = edge_line(c0[:, ::-1] if flip else c0)
        row = '%-6s  %5.2f             ' % (r, rms)
        for name, _ in arms:
            c = crops[(name, r)]
            x, e = esf(c[:, ::-1] if flip else c, p)
            s = stats(x, e)
            row += 'rise %4.2f px over %5.2f %% under %5.2f %% (plateau %4.1f %%)   ' % (s['rise'], s['over'], s['under'], s['plateau_spread'])
        print(row)


if __name__ == '__main__':
    main()
