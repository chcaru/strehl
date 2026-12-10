"""Veil lane, part 2: structure of the sensor's dark signal from lamp-off single RAWs.

  python sensor_dark.py <capture folder> <out.json> [--scratch DIR]

Every frame of the folder (the root's dark series: single RAWs, lamp off) is decoded with the capture
lane's helper (active area, black per site removed). Frames are grouped by (ISO, shutter). Reported
per class, over the four CFA sites (half-resolution lattices):

  level        mean over the frame per frame (black-level error and its frame-to-frame drift), DN
  sigma        robust pixel noise of a frame (1.4826 MAD), and of a difference of two frames / sqrt 2
  rows, cols   standard deviation of row means and column means of one lattice, split into the part
               fixed across frames (mean over frames) and the temporal part (frame minus that mean),
               against what white pixel noise alone gives (sigma / sqrt n); the fixed part is
               corrected for the temporal noise left in a mean of k frames
  halves       mean of the left half minus mean of the right half, per frame (DN), and the step at
               the middle (the 64 lattice columns either side)
  hot          sites over 8 / 20 / 100 DN in every frame of the class, and their median level
  neighbours   correlation of temporal noise (difference of two frames) between a photosite and its
               horizontal, vertical and two diagonal neighbours
"""
import argparse
import collections
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import common  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('folder')
ap.add_argument('out')
ap.add_argument('--scratch', default='C:/strehl-scratch/frontier/veil/tmp-dark')
a = ap.parse_args()

groups = common.groups(a.folder)
classes = collections.defaultdict(list)
for g in groups:
    for name in g['files']:
        classes[(g['iso'], round(g['shutter'], 4))].append(name)

result = {}
for (iso, shutter), names in sorted(classes.items()):
    frames = []
    for name in names:
        cfa, clip, pattern, meta = common.decode(a.folder, name, a.scratch)
        frames.append(cfa)
    frames = np.stack(frames)          # (k, H, W)
    k = len(frames)
    rec = {'iso': iso, 'shutter': shutter, 'frames': k, 'pattern': pattern, 'sites': {}}
    mean_frame = frames.mean(0)
    for sy in (0, 1):
        for sx in (0, 1):
            lat = frames[:, sy::2, sx::2]
            mlat = mean_frame[sy::2, sx::2]
            level = lat.mean((1, 2))
            med = np.median(lat[0])
            sig = 1.4826 * np.median(np.abs(lat[0] - med))
            dsig = 1.4826 * np.median(np.abs((lat[0] - lat[1]) - np.median(lat[0] - lat[1]))) / np.sqrt(2) if k > 1 else float('nan')
            rows = lat.mean(2)          # (k, h)
            cols = lat.mean(1)          # (k, w)
            out = {'level': [float(v) for v in level], 'sigma': float(sig), 'sigma_temporal': float(dsig)}
            for nm, prof, n in (('rows', rows, lat.shape[2]), ('cols', cols, lat.shape[1])):
                # remove the slow trend along the axis (running median of 65) so illumination or
                # amplifier glow does not count as row structure
                from scipy.ndimage import median_filter
                fixed = prof.mean(0)
                fixed_hp = fixed - median_filter(fixed, size=65, mode='nearest')
                temporal = prof - fixed[None, :]
                temporal = temporal - temporal.mean(1, keepdims=True)
                st = float(temporal.std() * np.sqrt(k / max(k - 1, 1)))
                white = float(dsig / np.sqrt(n)) if np.isfinite(dsig) else float(sig / np.sqrt(n))
                sf2 = float(fixed_hp.var() - st ** 2 / k)
                out[nm] = {'temporal_sd': st, 'fixed_sd': float(np.sqrt(max(sf2, 0.0))), 'fixed_raw_sd': float(fixed_hp.std()),
                           'white_expect': white, 'temporal_over_white': st / white,
                           'slow_range': float(np.ptp(median_filter(fixed, size=65, mode='nearest')))}
            h, w = lat.shape[1:]
            left = lat[:, :, :w // 2].mean((1, 2))
            right = lat[:, :, w // 2:].mean((1, 2))
            stepl = lat[:, :, w // 2 - 64:w // 2].mean((1, 2))
            stepr = lat[:, :, w // 2:w // 2 + 64].mean((1, 2))
            out['halves'] = {'left_minus_right': [float(v) for v in (left - right)], 'step_at_middle': [float(v) for v in (stepl - stepr)]}
            hot = {}
            mn = lat.min(0)
            for t in (8, 20, 100):
                sel = mn > t
                hot[str(t)] = {'count': int(sel.sum()), 'median_level': float(np.median(mlat[sel])) if sel.any() else None}
            out['hot'] = hot
            rec['sites'][pattern[sy][sx]] = out
    if k > 1:
        d = frames[0] - frames[1]
        d = d - np.median(d)
        d = np.clip(d, -12 * 1.5, 12 * 1.5)          # hot sites out
        v = float((d * d).mean())
        nb = {}
        for nm, (dy, dx) in (('horizontal', (0, 1)), ('vertical', (1, 0)), ('diagonal', (1, 1)), ('antidiagonal', (1, -1)),
                             ('two_across', (0, 2)), ('two_down', (2, 0))):
            H, W = d.shape
            y0, y1 = max(0, -dy), H - max(0, dy)
            x0, x1 = max(0, -dx), W - max(0, dx)
            a0 = d[y0:y1, x0:x1]
            a1 = d[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
            nb[nm] = float((a0 * a1).mean() / v)
        rec['neighbours'] = nb
        rec['diff_sigma'] = float(np.sqrt(v / 2))
    result['iso%d-%gs' % (iso, shutter)] = rec
    s = rec['sites']
    print('ISO %d %g s, %d frames:' % (iso, shutter, k))
    for site, o in s.items():
        print('  %-2s level %s  sigma %.3f (temporal %.3f)  rows: temporal %.4f fixed %.4f white %.4f (x%.2f)  cols: temporal %.4f fixed %.4f (x%.2f)  halves L-R %s step %s  hot>20: %d'
              % (site, np.round(o['level'], 3), o['sigma'], o['sigma_temporal'], o['rows']['temporal_sd'], o['rows']['fixed_sd'],
                 o['rows']['white_expect'], o['rows']['temporal_over_white'], o['cols']['temporal_sd'], o['cols']['fixed_sd'],
                 o['cols']['temporal_over_white'], np.round(o['halves']['left_minus_right'], 3), np.round(o['halves']['step_at_middle'], 3),
                 o['hot']['20']['count']))
    if 'neighbours' in rec:
        print('  neighbours', {k2: round(v2, 4) for k2, v2 in rec['neighbours'].items()})
json.dump(result, open(a.out, 'w'), indent=1)
