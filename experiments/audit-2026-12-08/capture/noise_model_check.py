"""Measured noise (auto - cross of one group) against the injected model, per band, on subject tiles.

  python noise_model_check.py <reference json> [...]

Model (strehl-core A7CR profile, ISO 100): var = 0.404 DN/e * m + 1.334^2 DN^2 per green sample; white
noise puts var / m^2 * (bins in band) / n^2 into a band of the contrast power. "Noise" measured this
way also holds any signal the two greens do not share (member misregistration, unshared aliasing,
PRNU), so a ratio above 1 at fine bands bounds those from above.
"""
import json
import sys

import numpy as np

import bands
import common

s = bands._setup(256, 1.0)
nb = np.bincount(s['band'].ravel()[s['band'].ravel() >= 0], minlength=3)
for path in sys.argv[1:]:
    ref = json.load(open(path))
    m = np.array([t['level_DN'] for t in ref['tiles']])
    N = np.array([t['noise'] for t in ref['tiles']])
    model = ((common.GAIN_DN_PER_E * m + common.READ_DN ** 2) / m ** 2)[:, None] * nb[None, :] / 256 ** 2
    r = N / model
    print(ref['label'], 'tiles', len(m), 'measured/model median (p25, p75) B1 B2 B3:',
          [(round(float(np.median(r[:, b])), 3), round(float(np.percentile(r[:, b], 25)), 3), round(float(np.percentile(r[:, b], 75)), 3)) for b in range(3)])
