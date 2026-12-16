"""Night 6 analysis: movement between exposures (jitter) and slow drift across a block, from the stored crops.

  python n6_drift.py <out dir> <tag> [...]

Input: n6_measure.py's crops (first green lattice, native 1024 x 1024 at lattice origin y 1100, x 1800).
Each crop: black subtracted, divided by its mean, a Hann window. Shifts by phase correlation
(skimage.registration.phase_cross_correlation, upsample 50), in lattice px (1 lattice px = 2 photosites).

- Fixed-focus blocks (one focus position): per member index (1 to 4), every group's frame against the first group's
  frame of the same member index (the sensor's pixel-shift position is the same, so a still stand gives 0). Per block:
  the shift's standard deviation over groups along y and x (pooled over the four member indices), the slope against
  time (px per minute) and the standard deviation left after the slope.
- Through-focus arms (one group a plane, 9 focus units apart): member 1 of each plane against member 1 of the plane
  before; the steps are summed into a path; per arm the standard deviation of the steps after a quadratic trend in the
  plane index is removed (jitter between planes), and the path's net drift per minute.

A control, run first: a frame against itself shifted by a known amount (integer and sub-pixel) and against itself
with the sensor noise of another frame, to show what the registration reads with no motion.
"""
import gzip
import json
import pathlib
import sys

import numpy as np
from scipy.ndimage import gaussian_filter
from skimage.registration import phase_cross_correlation

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import n6_common as C  # noqa: E402

out = pathlib.Path(sys.argv[1])
tags = sys.argv[2:]
W = np.outer(np.hanning(1024), np.hanning(1024))
# A band-pass (Gaussian 1.5 px less Gaussian 8 px) before the window, plain cross-correlation. Two earlier
# versions were dropped: no filter and no normalisation (the out-of-focus blobs low in the window dominate), and
# phase normalisation (on smeared frames it locks onto something the frames of one block share: F-on 2's frames read
# 0 against each other but 2 to 4 px, inconsistently, against a C7 frame). With the band-pass, F-on 2 reads the same
# offset against C7 and against itself (about (-1, +1.2) px, consistent to 0.3 px).
NORM = None


def crop(r):
    d = np.load(C.MDIR / 'crop' / r['stack'] / (r['frame'] + '.npz'))
    g = d['g'].astype(np.float64) - float(d['black'])
    return g


def prep(g):
    g = g / max(g.mean(), 1.0)
    return (gaussian_filter(g, 1.5) - gaussian_filter(g, 8.0)) * W


def shift(a, b):
    s, _, _ = phase_cross_correlation(prep(a), prep(b), upsample_factor=50, normalization=NORM)
    return -s  # how far b moved against a (y, x)


lines = []


def say(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


# control
r0 = C.rows(tags[0])
g0 = crop(r0[0])
from scipy.ndimage import shift as ndshift  # noqa: E402
for dy, dx in ((0, 0), (1, 0), (0.25, -0.5), (3.0, 1.5)):
    s = shift(g0, ndshift(g0, (dy, dx), order=3, mode='nearest'))
    say('control: planted (%.2f, %.2f) read (%.3f, %.3f)' % (dy, dx, s[0], s[1]))

res = {}
for tag in tags:
    rs = C.rows(tag)
    gs = C.groups(rs)
    foci = sorted({r['focus'] for r in rs})
    if len(foci) == 1:
        keys = list(gs)
        t = np.array([gs[k][0]['t_ms'] for k in keys]) / 60000.0
        t = t - t[0]
        per = []
        for m in range(4):
            ref = crop(gs[keys[0]][m])
            per.append(np.array([shift(ref, crop(gs[k][m])) for k in keys]))
        per = np.array(per)            # 4 x groups x 2
        sd = per.std(1).mean(0)        # per member index over groups, averaged
        slope, resid = [], []
        for ax in range(2):
            y = per[:, :, ax].mean(0)
            A = np.vstack([t, np.ones_like(t)]).T
            coef, *_ = np.linalg.lstsq(A, y, rcond=None)
            slope.append(float(coef[0]))
            resid.append(float(np.mean([np.std(per[m, :, ax] - A @ coef) for m in range(4)])))
        res[tag] = dict(kind='fixed', groups=len(keys), span_min=float(t[-1]), sd_y=float(sd[0]), sd_x=float(sd[1]),
                        slope_y_px_min=slope[0], slope_x_px_min=slope[1], resid_sd_y=resid[0], resid_sd_x=resid[1],
                        shifts=per.tolist())
        say('%-6s fixed %2d groups over %.1f min: sd y %.3f x %.3f | slope y %+.3f x %+.3f px/min | sd after slope '
            'y %.3f x %.3f (lattice px)' % (tag, len(keys), t[-1], sd[0], sd[1], slope[0], slope[1], resid[0],
                                           resid[1]))
    else:
        order = sorted(gs, key=lambda k: (gs[k][0]['focus'], gs[k][0]['t_ms']))
        # one group a plane: the last complete group at each focus
        byf = {}
        for k in sorted(gs, key=lambda k: gs[k][0]['t_ms']):
            byf[gs[k][0]['focus']] = k
        keys = [byf[f] for f in sorted(byf)]
        t = np.array([gs[k][0]['t_ms'] for k in keys]) / 60000.0
        steps = np.array([shift(crop(gs[a][0]), crop(gs[b][0])) for a, b in zip(keys[:-1], keys[1:])])
        x = np.arange(len(steps))
        resid = []
        for ax in range(2):
            c = np.polyfit(x, steps[:, ax], 2)
            resid.append(float(np.std(steps[:, ax] - np.polyval(c, x))))
        path = np.cumsum(steps, 0)
        span = t[-1] - t[0]
        res[tag] = dict(kind='through-focus', planes=len(keys), span_min=float(span), step_resid_sd_y=resid[0],
                        step_resid_sd_x=resid[1], net_y=float(path[-1, 0]), net_x=float(path[-1, 1]),
                        steps=steps.tolist())
        say('%-6s through focus %2d planes over %.1f min: step sd after a quadratic trend y %.3f x %.3f | net path '
            'y %+.2f x %+.2f px (focus breathing included)' % (tag, len(keys), span, resid[0], resid[1],
                                                               path[-1, 0], path[-1, 1]))
out.mkdir(parents=True, exist_ok=True)
name = '-'.join(tags)
(out / ('drift-%s.json' % name)).write_text(json.dumps(res))
(out / ('drift-%s.txt' % name)).write_text('\n'.join(lines) + '\n', encoding='utf-8')
