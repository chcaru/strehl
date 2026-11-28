"""Exposure ladder at one focus position: how bright are the wing's glints, and what would
each choice of highlight exposure hold?

  python ladder.py <folder> <out.json> [prefix] [rungs]

Frames <prefix>-1.ARW .. (rig script l4-focused.txt: 2.5 s, 0.6 s, 1/6, 1/25, 1/100 at f/5.6,
ISO 100; l2-aperture.txt adds 1/400 and 1/1600).
Per site the radiance is read from the longest exposure that is not pinned there, scaled by the
measured ratio between neighbouring rungs (median over sites well exposed in both), so the
nominal shutter values are not trusted. Radiance is in units of the 2.5 s frame's full scale.
"""
import json
import pathlib
import sys

import numpy as np

import raws

PREFIX = sys.argv[3] if len(sys.argv) > 3 else 'a'
TIMES = [2.5, 0.6, 1 / 6, 1 / 25, 1 / 100, 1 / 400, 1 / 1600][:int(sys.argv[4]) if len(sys.argv) > 4 else 7]
folder = pathlib.Path(sys.argv[1])
frames = [raws.load(folder / ('%s-%d.ARW' % (PREFIX, i + 1))) for i in range(len(TIMES))]
full = raws.PIN - 512.0

# Measured ratio between neighbouring rungs: sites between 8 % and 80 % of full scale in the
# longer one and above 30 DN in the shorter.
ratios = [1.0]
for a, b in zip(frames[:-1], frames[1:]):
    m = (a['cfa'] > 0.08 * full) & (a['cfa'] < 0.8 * full) & (b['cfa'] > 30) & ~a['clip']
    r = float(np.median(a['cfa'][m] / b['cfa'][m])) if m.sum() > 2000 else float('nan')
    ratios.append(r)
nominal = [1.0] + [TIMES[i] / TIMES[i + 1] for i in range(len(TIMES) - 1)]
scale = np.cumprod([1.0] + [r if np.isfinite(r) else n for r, n in zip(ratios[1:], nominal[1:])])

radiance = np.full(frames[0]['cfa'].shape, np.nan, np.float32)
rung = np.full(frames[0]['cfa'].shape, -1, np.int8)
for i, f in enumerate(frames):
    need = np.isnan(radiance) & ~f['clip']
    radiance[need] = f['cfa'][need] * scale[i] / full
    rung[need] = i
never = np.isnan(radiance)
radiance[never] = frames[-1]['cfa'][never] * scale[-1] / full

out = {'times': TIMES, 'measured_step_ratio': ratios, 'nominal_step_ratio': nominal,
       'cumulative_scale': scale.tolist(), 'sites': int(radiance.size),
       'pinned_per_frame': [int(f['clip'].sum()) for f in frames],
       'pinned_share_per_frame': [float(f['clip'].mean()) for f in frames],
       'raw_max_per_frame': [f['raw_max'] for f in frames]}
edges = [0.25, 0.5, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096]
out['sites_above'] = {str(e): int((radiance > e).sum()) for e in edges}
out['radiance_percentiles'] = {str(p): float(np.percentile(radiance, p)) for p in (50, 90, 99, 99.9, 99.99, 99.999, 100)}
# Per colour.
pat, col = frames[0]['pattern'], frames[0]['colours']
per = {}
for y in (0, 1):
    for x in (0, 1):
        c = col[pat[y, x]] + ('%d%d' % (y, x))
        r = radiance[y::2, x::2]
        per[c] = {str(e): int((r > e).sum()) for e in (1, 4, 16, 64, 256, 1024)}
out['sites_above_per_colour'] = per

# What a single highlight exposure R times shorter than the base holds, and the photon
# signal-to-noise of a site just above the base's clip in that exposure (gain 0.404 DN/e-,
# read noise 1.3 DN): the hand-over penalty.
gain = 0.404
penalty = {}
for R in (4, 8, 16, 32, 64, 150, 256, 1024):
    dn = full / R
    snr = dn / np.sqrt(dn * gain + 1.3 ** 2)
    base = full / np.sqrt(full * gain + 1.3 ** 2)
    lost = int((radiance > R).sum())
    penalty[str(R)] = {'sites_still_pinned': lost, 'snr_just_above_handover': float(snr), 'snr_just_below': float(base)}
out['single_companion'] = penalty
pathlib.Path(sys.argv[2]).write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
np.savez_compressed(pathlib.Path(sys.argv[2]).with_suffix('.npz'), radiance_bin8=radiance[: radiance.shape[0] // 8 * 8, : radiance.shape[1] // 8 * 8]
                    .reshape(radiance.shape[0] // 8, 8, radiance.shape[1] // 8, 8).max(axis=(1, 3)))
