"""Fit |walk| = A (1 - exp(-(t - 1) / tau)) ... as the law's form: walk from where it settles,
amplitude_px * exp(-t / tau) px, t minutes since the plug went on; probes are referenced to t = 1 min.
Prints the fitted law per arm and the minutes until its rate is under 0.2 px/min, for the magnitude and
for down/across separately."""
import json
import math
import sys

import numpy as np
from scipy.optimize import curve_fit

r = json.load(open(sys.argv[1]))
for arm in ('warm_idle', 'warm_capturing'):
    p = r['sections'][arm]['data']['probes']
    t = np.array([q['minutes_on'] for q in p])
    ty = np.array([q['ty'] for q in p])
    tx = np.array([q['tx'] for q in p])
    mag = np.hypot(ty, tx)

    def f(t, amp, tau):
        # position relative to t = 1: amp (exp(-1/tau) - exp(-t/tau)), settles at amp exp(-1/tau)
        return amp * (np.exp(-1.0 / tau) - np.exp(-t / tau))

    (amp, tau), cov = curve_fit(f, t, mag, p0=(9.0, 5.0))
    se = np.sqrt(np.diag(cov))
    resid = mag - f(t, amp, tau)
    rate0 = amp / tau
    wait = tau * math.log(rate0 / 0.2) if rate0 > 0.2 else 0.0

    # two-axis: rate = hypot(rate_y, rate_x) with each axis's own law (from the lane's fits)
    laws = r['sections'][arm]['data']['laws']
    by, tyau = abs(laws['ty']['exp']['b']), laws['ty']['exp']['tau_min']
    bx, txau = abs(laws['tx']['exp']['b']), laws['tx']['exp']['tau_min']

    def rate2(t):
        return math.hypot(by / tyau * math.exp(-t / tyau), bx / txau * math.exp(-t / txau))

    t2 = next((s / 10 for s in range(0, 3000) if rate2(s / 10) < 0.2), None)
    print(f'{arm}: |walk| law amplitude {amp:.2f} +- {se[0]:.2f} px, tau {tau:.2f} +- {se[1]:.2f} min, '
          f'resid rms {np.sqrt(np.mean(resid ** 2)):.3f} px; under 0.2 px/min after {wait:.1f} min; '
          f'two-axis laws: {t2} min; down-only law: {tyau * math.log(by / tyau / 0.2):.1f} min')
