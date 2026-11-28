"""Signal and noise of two render arms from their odd/even half-stacks.

  python halfstack.py <folder> <arm A label> <arm B label> <out.json>

Reads <label>-odd-master.tiff and <label>-even-master.tiff (linear float RGB, same alignment
map). Per 256 px tile and per frequency band of the green channel:
  noise power  N = power of (odd - even) / 2      (what is not common to the halves)
  signal power S = power of (odd + even) / 2 - N  (what is common)
Tiles are classed on arm A's sum image: "ground" = the darkest fifth by mean level, and of
those the half with the least mid-band power (the flat-ROI control: its S should be about
zero and its N is the noise an arm leaves on plain ground); "subject" = tiles whose mean is
above the frame's median and that are not near clipping. Reported per band: median over
tiles of B/A for N and S, and of S/N in each arm.

Known blind spots of this instrument (project notes): "signal" also counts sensor pattern
and anything the two halves share that is not the subject; content sharp in one plane only
differs between the halves and reads as noise.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

T = 256
BANDS = [(0.03, 0.08), (0.08, 0.16), (0.16, 0.24), (0.24, 0.32), (0.32, 0.45)]
folder = pathlib.Path(sys.argv[1])
arm_a, arm_b, out = sys.argv[2], sys.argv[3], sys.argv[4]


def green(label):
    a = tifffile.imread(folder / (label + '-master.tiff'))
    return np.ascontiguousarray(a[..., 1], dtype=np.float32)


fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
radius = np.hypot(fy, fx)
masks = [(radius >= lo) & (radius < hi) for lo, hi in BANDS]
window = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
wnorm = float((window ** 2).sum())


def band_power(tile):
    f = np.fft.fft2((tile - tile.mean()) * window)
    p = (f.real ** 2 + f.imag ** 2) / wnorm
    return [float(p[m].mean()) for m in masks]


def arm(label):
    o, e = green(label + '-odd'), green(label + '-even')
    s, d = (o + e) / 2, (o - e) / 2
    del o, e
    h, w = s.shape
    rows = []
    for y in range(0, h - T + 1, T):
        for x in range(0, w - T + 1, T):
            ts, td = s[y:y + T, x:x + T], d[y:y + T, x:x + T]
            ps, pn = band_power(ts), band_power(td)
            rows.append({'y': y, 'x': x, 'mean': float(ts.mean()), 'max': float(ts.max()),
                         'sum': ps, 'noise': pn})
    return rows


a, b = arm(arm_a), arm(arm_b)
mean = np.array([r['mean'] for r in a])
peak = np.array([r['max'] for r in a])
mid = np.array([r['sum'][1] for r in a])
dark = mean <= np.percentile(mean, 20)
ground = dark & (mid <= np.median(mid[dark]))
subject = (mean > np.median(mean)) & (peak < 0.8)
report = {'tiles': len(a), 'ground_tiles': int(ground.sum()), 'subject_tiles': int(subject.sum()), 'bands': []}
for i, (lo, hi) in enumerate(BANDS):
    na, nb = np.array([r['noise'][i] for r in a]), np.array([r['noise'][i] for r in b])
    sa = np.array([r['sum'][i] for r in a]) - na
    sb = np.array([r['sum'][i] for r in b]) - nb
    row = {'cycles_per_px': [lo, hi]}
    for name, sel in (('ground', ground), ('subject', subject)):
        ok = sel & (na > 0) & (nb > 0)
        row[name] = {
            'noise_B_over_A': float(np.median(nb[ok] / na[ok])),
            'signal_over_noise_A': float(np.median(sa[ok] / na[ok])),
            'signal_over_noise_B': float(np.median(sb[ok] / nb[ok])),
            'signal_B_over_A': float(np.median(sb[ok & (sa > na)] / sa[ok & (sa > na)])) if (ok & (sa > na)).sum() > 10 else None,
            'tiles_with_signal_above_noise': int((ok & (sa > na)).sum())}
    report['bands'].append(row)
pathlib.Path(out).write_text(json.dumps(report, indent=1))
print(json.dumps(report, indent=1))
