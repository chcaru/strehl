"""Band power of two full linear masters on the harness's subject tiles.

  python full-bands.py DEFAULT_MASTER SWITCH_MASTER [--channel 1]

The harness's subject tiles (256 px; mean above the median, peak under 0.8 of the
largest, chosen on the default), per band (its five) the median over those tiles of the
switch's power over the default's, and the share of tiles where the switch has more.
A full render carries scene and noise together: in the coarse bands noise is negligible
and the ratio is the subject's signal; in the fine bands it mixes both. What fools it:
a tone or white change (none on linear masters of one stack) and noise in fine bands.
"""
import argparse
import json

import numpy as np
import tifffile

T = 256
BANDS = [(0.03, 0.08), (0.08, 0.16), (0.16, 0.24), (0.24, 0.32), (0.32, 0.45)]
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
r = np.hypot(fy, fx)
masks = [(r >= lo) & (r < hi) for lo, hi in BANDS]
win = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)


def power(t):
    f = np.fft.fft2((t - t.mean()) * win)
    p = f.real ** 2 + f.imag ** 2
    return np.array([p[m].mean() for m in masks])


ap = argparse.ArgumentParser()
ap.add_argument('default')
ap.add_argument('switch')
ap.add_argument('--channel', type=int, default=1)
a = ap.parse_args()
d = np.ascontiguousarray(tifffile.imread(a.default)[..., a.channel], dtype=np.float32)
s = np.ascontiguousarray(tifffile.imread(a.switch)[..., a.channel], dtype=np.float32)
h, w = d.shape
tiles = [(y, x) for y in range(0, h - T + 1, T) for x in range(0, w - T + 1, T)]
mean = np.array([d[y:y + T, x:x + T].mean() for y, x in tiles])
peak = np.array([d[y:y + T, x:x + T].max() for y, x in tiles])
subject = (mean > np.median(mean)) & (peak < 0.8 * peak.max())
ratios = np.array([power(s[y:y + T, x:x + T]) / power(d[y:y + T, x:x + T])
                   for (y, x), k in zip(tiles, subject) if k])
out = {'subject_tiles': int(subject.sum()), 'channel': a.channel,
       'median_power_switch_over_default': [round(float(v), 4) for v in np.median(ratios, 0)],
       'share_switch_higher': [round(float(v), 3) for v in (ratios > 1).mean(0)],
       'mean_level_switch_over_default': round(float(np.median([s[y:y + T, x:x + T].mean() / d[y:y + T, x:x + T].mean()
                                                                for (y, x), k in zip(tiles, subject) if k])), 4)}
print(json.dumps(out))
