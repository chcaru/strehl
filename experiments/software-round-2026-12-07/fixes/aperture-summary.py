"""Fixes lane, item 2: the aperture controls' readings against what they must read.

  python aperture-summary.py <folder of aperture-controls.ps1 JSON>

For each run: the control, each compared arm's fine and mid ratios with their bootstrap errors, the
choice and reason under the new margin (10 %), and the choice the old margin (5 %) would have made
(`choose` re-applied to the JSON's numbers). For the planted runs, each ring's predicted amplitude
ratio: the discrete Gaussian's separable transfer exp(-s^2 (2 - cos 2 pi fx - cos 2 pi fy)),
its square averaged uniformly over the ring's annulus (cycles per lattice sample, the engine's ring
edges), then the square root. A uniform weight over the annulus is an assumption (the subject's
power is not uniform in direction), so agreement is expected to a few per cent, not exactly.
"""
import json
import math
import pathlib
import re
import sys

EDGES = [0.03, 0.06, 0.12, 0.20, 0.30, 0.40, 0.50]


def predicted(s):
    out = []
    n = 400
    for lo, hi in zip(EDGES, EDGES[1:]):
        acc, cnt = 0.0, 0
        for i in range(n):
            for j in range(n):
                fx, fy = (i + 0.5) / n * hi, (j + 0.5) / n * hi
                r = math.hypot(fx, fy)
                if lo <= r < hi:
                    h = math.exp(-s * s * (2 - math.cos(2 * math.pi * fx) - math.cos(2 * math.pi * fy)))
                    acc += h * h
                    cnt += 1
        out.append(math.sqrt(acc / cnt))
    return out


def choose(reference, compared, share):
    arms = [(reference, 1.0, 0.0)] + [(c['f_number'], c['fine'], c['fine_error'])
                                     for c in compared if c.get('measured')]
    best = max(arms, key=lambda a: a[1])
    tied = [a for a in arms if best[1] - a[1] <= max(2.0 * math.hypot(a[2], best[2]), share * best[1])]
    return min(a[0] for a in tied)


folder = pathlib.Path(sys.argv[1])
for path in sorted(folder.glob('*.json')):
    j = json.loads(path.read_text(encoding='utf-8'))
    c0 = j['control']
    print('== %s: control %.4f +- %.4f (%s, %d tiles); choice %s (%s)' % (
        path.stem, c0['fine'], c0['fine_error'], 'passed' if c0['passed'] else 'FAILED', c0['tiles'],
        j['choice'], j['reason']))
    ref = j.get('reference') or 800
    print('   choice under the old 5 %% margin: %s' % choose(ref, j['compared'], 0.05))
    for c in j['compared']:
        print('   f %d: fine %.4f +- %.4f, mid %.4f +- %.4f, %d tiles' % (
            c['f_number'], c['fine'], c['fine_error'], c['mid'], c['mid_error'], c['tiles']))
        print('      rings ' + ' '.join('%.3f' % r for r in c['by_ring']))
    m = re.search(r'plant-([0-9.]+)', path.stem)
    if m:
        print('      plant ' + ' '.join('%.3f' % r for r in predicted(float(m.group(1)))) + '  (predicted)')
