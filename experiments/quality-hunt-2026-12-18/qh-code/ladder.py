"""qh-code-04: a ladder rung's samples are resampled twice.

    python -I ladder.py <highlight-report.jsonl>

`merge_ladder` (crates/strehl-cli/src/highlight-fusion.rs:1456-1489) takes a shorter rung's value at the
longest rung's photosite by Catmull-Rom interpolation at the measured rung shift (`Assembled::interpolate`,
:1973, weights `cr`, :1997) and stores it as u16 in the longest rung's members; the gather then pulls the
companion through its own placement with Catmull-Rom again. A value that never passed through the ladder is
pulled once. This script (1) reads the rung shifts a render recorded, (2) gives the extra interpolation's
transfer at those shifts with the product's weights, and (3) passes a glint core (Gaussian, sigma 0.6 px)
through one and through two Catmull-Rom interpolations and reports its peak.
"""
import json
import sys

import numpy as np


def cr(f):
    f2, f3 = f * f, f * f * f
    return np.array([-0.5 * f3 + f2 - 0.5 * f, 1.5 * f3 - 2.5 * f2 + 1.0, -1.5 * f3 + 2.0 * f2 + 0.5 * f,
                     0.5 * f3 - 0.5 * f2])


def transfer(f, nu):
    w = cr(f)
    pos = np.array([-1, 0, 1, 2]) - f
    return abs(np.sum(w * np.exp(-2j * np.pi * nu * pos)))


def interp(signal, shift):
    """Value at i + shift for every i, from samples `signal` (1-D, edge clamped)."""
    n = len(signal)
    i0 = np.floor(shift)
    f = shift - i0
    w = cr(f)
    out = np.zeros(n)
    for t in range(4):
        idx = np.clip(np.arange(n) + int(i0) - 1 + t, 0, n - 1)
        out += w[t] * signal[idx]
    return out


rows = [json.loads(l) for l in open(sys.argv[1])]
shifts = np.array([s for r in rows if r.get('ladder') for s in r['ladder']['shifts']])
replaced = sum(r['ladder']['replaced'] for r in rows if r.get('ladder'))
frac = np.abs(shifts - np.round(shifts))
print(f'{len(shifts)} rung shifts; photosites given a shorter rung\'s value: {replaced}')
print(f'fractional part |x| median {np.median(frac[:, 0]):.3f} p95 {np.percentile(frac[:, 0], 95):.3f}; '
      f'|y| median {np.median(frac[:, 1]):.3f} p95 {np.percentile(frac[:, 1], 95):.3f}')
print('extra interpolation transfer at 0.125 / 0.25 / 0.375 / 0.5 cycles per px:')
for f in (0.0, float(np.median(frac[:, 1])), float(np.percentile(frac[:, 1], 95)), 0.5):
    print(f'  fractional shift {f:.3f}: ' + ' / '.join(f'{transfer(f, nu):.3f}' for nu in (0.125, 0.25, 0.375, 0.5)))
x = np.arange(64, dtype=float)
print('glint core, Gaussian sigma 0.6 px, peak after the gather alone and after rung + gather '
      '(gather fraction 0.3, each pixel phase of the core averaged):')
for f in (float(np.median(frac[:, 1])), float(np.percentile(frac[:, 1], 95))):
    once, twice = [], []
    for phase in np.linspace(0, 1, 16, endpoint=False):
        core = np.exp(-0.5 * ((x - 32 - phase) / 0.6) ** 2)
        once.append(interp(core, 0.3).max())
        twice.append(interp(interp(core, f), 0.3 - f).max())
    print(f'  rung fraction {f:.3f}: once {np.mean(once):.3f}, twice {np.mean(twice):.3f} '
          f'({100 * (np.mean(twice) / np.mean(once) - 1):+.1f} %)')
