"""Blur and wander of glints against exposure time, at one focus position.

  python shutter-series.py <capture folder> <scratch folder> <out.json> [largest size at 1/60 s, px^2, default 6]

The capture is twenty single shots at one focus position, the shutter cycling through
1/60, 1/15, 1/4, 1 and 2.5 s four times (rig/twins.py, label shutter-series-20105). A compact glint
is a near point source. If the specimen sways against the camera during an exposure, a long exposure
smears the glint (its variance grows, per axis) and averages its position; a short exposure freezes
it at wherever the sway had it (its position scatters from frame to frame). For a steady sway slower
than the long exposure and faster than the gap between frames the two must agree:
variance added to the size at long exposure = variance of the position at short exposure.

Measured on red and green photosites (blue carries no glint light on this subject), red divided by
the glint's own red/green ratio. A glint is dropped from a frame where any photosite in its window is
at the RAW clip. The slow walk of the whole picture (thermal, about 0.2 px a minute here) is removed
from the positions by a straight line in time fitted over all twenty frames.

Controls: (1) the size difference between the two halves of the 1/60 s frames (frames 1, 3 against
2, 4) must be zero within its error: it is the noise floor of a size difference. (2) Position scatter
is reported after removing each frame's common shift too: what is left is the centroid noise of one
glint, which bounds how small a sway this can see.
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

import raws

spec = importlib.util.spec_from_file_location('gt', pathlib.Path(__file__).with_name('glint-track.py'))
gt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gt)
HALF, YY, XX = gt.HALF, gt.YY, gt.XX
NAMES = {65596: '1/60', 65551: '1/15', 65540: '1/4', 655370: '1', 1638410: '2.5'}
SECONDS = {65596: 1 / 60, 65551: 1 / 15, 65540: 0.25, 655370: 1.0, 1638410: 2.5}

src, scratch, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
events = [json.loads(line) for line in open(src / 'events.jsonl', encoding='utf-8')]
shots = []
for e in events:
    if e['event'] == 'capture_buffered':
        for f in e['data']['response']['files']:
            shots.append((f['name'], e['data']['exposure']['shutter'], e['unix_ms'] / 1000))
shots.sort()
print(len(shots), 'frames', [NAMES[s[1]] for s in shots])


def load(name):
    arw = raws.restore(src / (name + '.straw'), scratch)
    d = raws.load(arw)
    arw.unlink()
    return d


def letters(d):
    return np.array([[d['colours'][d['pattern'][y, x]] for x in (0, 1)] for y in (0, 1)])


# seeds from the first 1/15 s frame
first = next(i for i, s in enumerate(shots) if s[1] == 65551)
d = load(shots[first][0])
k = np.array([1, 2, 1], np.float32) / 4
lum = ndimage.convolve1d(ndimage.convolve1d(d['cfa'], k, axis=0, mode='nearest'), k, axis=1, mode='nearest')
sm = ndimage.gaussian_filter(lum, 1.0)
ys, xs = np.nonzero((sm == ndimage.maximum_filter(sm, size=9)) & (sm > 150))
shape = lum.shape
keep = (ys > 40) & (ys < shape[0] - 40) & (xs > 40) & (xs < shape[1] - 40)
ys, xs = ys[keep], xs[keep]
pk = sm[ys, xs]
pts = np.stack([ys, xs], 1)
iso = np.ones(len(ys), bool)
for a, nb in enumerate(cKDTree(pts).query_ball_point(pts, 14)):
    for b in nb:
        if b != a and pk[b] > 0.2 * pk[a]:
            iso[a] = False
            break
seeds = pts[iso][np.argsort(-pk[iso])][:4000].astype(np.float64)
print('seeds', len(seeds))
letter = letters(d)
del d, lum, sm

n, F = len(seeds), len(shots)
cen = np.full((n, F, 2), np.nan)
C = np.full((n, F, 3), np.nan)
S = np.full((n, F), np.nan)
ok = np.zeros((n, F), bool)
apr = np.full((n, F, 2), np.nan)        # aperture means red, green
iy, ix = np.round(seeds[:, 0]).astype(int), np.round(seeds[:, 1]).astype(int)
par_y = (iy[:, None, None] + YY[None].astype(int)) % 2
par_x = (ix[:, None, None] + XX[None].astype(int)) % 2
col = letter[par_y, par_x]
green, red = col == 'G', col == 'R'
frames_v, frames_clip = [], []
for j, (name, shutter, when) in enumerate(shots):
    d = load(name)
    v = np.stack([d['cfa'][a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy, ix)])
    clip = np.stack([d['clip'][a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy, ix)]).any((1, 2))
    bg = np.array([np.median(v[a][gt.RING & green[a]]) for a in range(n)], np.float32)
    v = v - bg[:, None, None]
    rr = np.hypot(YY, XX)[None] < 6
    apr[:, j, 0] = (v * (red & rr)).sum((1, 2)) / np.maximum((red & rr).sum((1, 2)), 1)
    apr[:, j, 1] = (v * (green & rr)).sum((1, 2)) / np.maximum((green & rr).sum((1, 2)), 1)
    frames_v.append(v.astype(np.float32))
    frames_clip.append(clip)
    print(name, NAMES[shutter], 'clipped glints', int(clip.sum()), flush=True)
with np.errstate(invalid='ignore', divide='ignore'):
    ratio = np.nanmedian(np.where(apr[:, :, 1] > 5, apr[:, :, 0] / apr[:, :, 1], np.nan), 1)
usable = np.isfinite(ratio) & (ratio > 0.08)
w = green | (red & usable[:, None, None])
for j in range(F):
    vn = np.where(red, frames_v[j] / np.where(usable, ratio, 1)[:, None, None], frames_v[j])
    c1, C1, S1, ok1 = gt.adaptive(vn, w, np.zeros(n, np.float32), np.zeros(n, np.float32))
    cen[:, j], C[:, j], S[:, j] = c1, C1, S1
    ok[:, j] = ok1 & ~frames_clip[j] & usable
del frames_v

shutters = np.array([s[1] for s in shots])
times = np.array([s[2] for s in shots])
times = times - times[0]
size = 0.5 * (C[:, :, 0] + C[:, :, 1])
short = shutters == 65596
compact = ok[:, short].all(1) & (np.nanmedian(size[:, short], 1) < float(sys.argv[4] if len(sys.argv) > 4 else 6.0)) & (np.nanmedian(S[:, short], 1) > 0)
print('seeds usable', int(usable.sum()), 'ok in all four 1/60 s frames', int(ok[:, short].all(1).sum()),
      'size quartiles at 1/60', np.nanpercentile(size[:, short][ok[:, short].all(1)], [10, 25, 50, 75]).round(2))
print('compact glints measured in all four 1/60 s frames', int(compact.sum()))


def med(v):
    v = v[np.isfinite(v)]
    if len(v) < 8:
        return {'n': int(len(v))}
    m = float(np.median(v))
    return {'n': int(len(v)), 'median': round(m, 4),
            'se': round(float(1.2533 * 1.4826 * np.median(np.abs(v - m)) / np.sqrt(len(v))), 4)}


res = {'frames': F, 'seeds': int(n), 'compact': int(compact.sum()), 'series_seconds': float(times[-1]), 'by_shutter': {}}
ref = np.nanmean(np.where(ok[:, short], C[:, short].transpose(2, 0, 1), np.nan), 2).T          # n,3 at 1/60
for code in (65596, 65551, 65540, 655370, 1638410):
    m = shutters == code
    good = compact & (ok[:, m].sum(1) >= 3)
    cm = np.nanmean(np.where(ok[:, m], C[:, m].transpose(2, 0, 1), np.nan), 2).T
    res['by_shutter'][NAMES[code]] = {
        'glints': int(good.sum()),
        'yy_px2': med(cm[good, 0]), 'xx_px2': med(cm[good, 1]),
        'yy_minus_short': med((cm[:, 0] - ref[:, 0])[good]), 'xx_minus_short': med((cm[:, 1] - ref[:, 1])[good])}
# control 1: halves of the 1/60 s frames
si = np.nonzero(short)[0]
ha = np.nanmean(C[:, si[[0, 2]]], 1)
hb = np.nanmean(C[:, si[[1, 3]]], 1)
res['control_halves_of_short'] = {'yy': med((ha[:, 0] - hb[:, 0])[compact]), 'xx': med((ha[:, 1] - hb[:, 1])[compact])}

# positions: common shift per frame against each glint's mean, slow walk removed
pos = np.where(ok[:, :, None], cen, np.nan)
good = compact & (ok.sum(1) >= 8)
rel = pos - np.nanmean(pos, 1, keepdims=True)
common = np.nanmedian(rel[good], 0)                               # F,2
A = np.stack([np.ones(F), times], 1)
trend = A @ np.linalg.lstsq(A, common, rcond=None)[0]
sway = common - trend
res['walk_px_per_minute'] = [round(float(x), 3) for x in np.linalg.lstsq(A, common, rcond=None)[0][1] * 60]
res['common_shift_px'] = {'time_s': [round(float(t), 1) for t in times], 'shutter': [NAMES[s] for s in shutters],
                          'y': [round(float(v), 3) for v in sway[:, 0]], 'x': [round(float(v), 3) for v in sway[:, 1]]}
res['position_scatter_by_shutter'] = {}
for code in (65596, 65551, 65540, 655370, 1638410):
    m = shutters == code
    res['position_scatter_by_shutter'][NAMES[code]] = {'y_rms': round(float(np.sqrt((sway[m, 0] ** 2).mean())), 3),
                                                       'x_rms': round(float(np.sqrt((sway[m, 1] ** 2).mean())), 3)}
left = rel - common[None]
res['single_glint_centroid_noise_px'] = {'y': med(np.nanstd(left[good][:, short, 0], 1)), 'x': med(np.nanstd(left[good][:, short, 1], 1))}
json.dump(res, open(out, 'w'), indent=1)
print(json.dumps(res, indent=1))
