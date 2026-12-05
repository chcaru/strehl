"""Lamp ripple and sensor readout time from 1/1000 s frames of a still scene.

  python lamp-ripple.py <capture folder> <scratch folder> <out.json>

A lamp on mains flickers at twice the mains frequency. With a rolling readout each row is exposed at
a different time, so a short exposure carries the flicker as horizontal bands, at a different phase in
every frame. The scene is the same in all frames, so the ratio of one frame's row sums to the mean of
all frames leaves only the lamp. Its dominant period in rows, with the lamp frequency known (120 Hz on
60 Hz mains), is the readout time; its depth is the lamp's ripple.

Control: the row order shuffled must lose the peak; a planted 5 % ripple of 300 rows period on the
mean profile with the measured noise must read back.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

import raws

src, scratch, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
profiles = []
for f in sorted(src.glob('*.straw')):
    arw = raws.restore(f, scratch)
    d = raws.load(arw)
    arw.unlink()
    cfa = d['cfa']
    rows = cfa.reshape(cfa.shape[0] // 2, 2, -1).sum((1, 2))          # one value per row pair
    profiles.append(rows)
    print(f.name, round(float(cfa.mean()), 3), flush=True)
P = np.array(profiles)
mean = P.mean(0)
sm = lambda v, n=24: ndimage.uniform_filter1d(v, n, mode='nearest')
base = sm(mean)
rel = np.array([sm(p) / base - 1 for p in P])
# keep rows that carry light
good = base > np.percentile(base, 30)
res = {'frames': len(P), 'row_pairs': int(P.shape[1]), 'mean_level_dn_per_site': float(mean.mean() / (2 * P.shape[1] * 3))}
spec = []
n = P.shape[1]
freqs = np.fft.rfftfreq(n)
for r in rel:
    v = np.where(good, r, 0)
    v = v - v.mean()
    spec.append(np.abs(np.fft.rfft(v * np.hanning(n))) ** 2)
spec = np.array(spec)
tot = spec.mean(0)
lo, hi = 3, n // 60                       # periods from n/3 rows down to 60 row pairs
k = lo + int(np.argmax(tot[lo:hi]))
res['peak_cycles_per_frame'] = int(k)
res['peak_period_row_pairs'] = float(n / k)
res['peak_over_median_spectrum'] = float(tot[k] / np.median(tot[lo:hi]))
res['rms_relative_per_frame'] = [float(np.sqrt((r[good] ** 2).mean())) for r in rel]
res['frame_mean_relative'] = [float(p.sum() / mean.sum() - 1) for p in P]
rng = np.random.default_rng(1)
perm = rng.permutation(n)
sh = np.mean([np.abs(np.fft.rfft((np.where(good, r, 0) - np.where(good, r, 0).mean())[perm] * np.hanning(n))) ** 2 for r in rel], 0)
res['shuffled_peak_over_median'] = float(sh[lo:hi].max() / np.median(sh[lo:hi]))
json.dump(res, open(out, 'w'), indent=1)
np.save(out.replace('.json', '-rel.npy'), rel.astype(np.float32))
print(json.dumps(res, indent=1))
print('top spectral bins (cycles per frame: power/median):', [(int(i), round(float(tot[i] / np.median(tot[lo:hi])), 1)) for i in np.argsort(-tot[lo:hi])[:8] + lo])
