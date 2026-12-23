"""The fault zoo: every kept capsule against any number of rules.   python -B zoo.py        reads G:/strehl-work/tb2-lab/zoo/*.npz, made by capsule.py ... pin

A rule is one line here. A cell is the light at the fault's place; the default's light is the reference, since at these places the default holds the skin. Times: one process, 6 threads."""
import glob
import pathlib
import sys
import time

import numpy as np
import torch

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-hazerule/experiments/quality-fixes-2026-12-18/reviews/qf-hazerule/scripts')
import st as T  # noqa: E402
from st import S  # noqa: E402

torch.set_num_threads(6)


def floor(P, fr, line, c0):
    O, L = dict(P), T.light(P)
    beta = torch.tensor([f[0][0] for f in fr]).float().view(-1, 1, 1)
    for q in range(2, 8):
        l = L[q].clamp(min=1.)
        c = ((P['e0_%d' % q] - 1).clamp(min=0) * (beta * (line[0] * l + line[1])).clamp(min=1.)).sqrt() / l
        O['e0_%d' % q] = P['e0_%d' % q] * (c / c0 - 1).clamp(0, 1)
    return O


RULES = {'default': (None, 0), 'rule': ({}, 0), 'softer, k 8': (dict(k=8), 0), 'gentler, k 4': (dict(k=4), 0), 'later, 1.4 to 2.8': (dict(lo=1.4, hi=2.8), 0),
         'later, 6 to 12': (dict(lo=6., hi=12.), 0), 'floor 2 %': ({}, .02), 'floor 4 %': ({}, .04), 'floor 8 %': ({}, .08)}
t0 = time.time()
F = sorted(glob.glob('G:/strehl-work/tb2-lab/zoo/*.npz'))
print('%-18s' % 'light, DN', ' '.join('%14s' % pathlib.Path(f).stem for f in F))
R = {a: [] for a in RULES}
for f in F:
    z = np.load(f)
    V, fr, (x, y) = z['V'], [([float(v) for v in a[0]], [float(v) for v in a[1]]) for a in z['fr']], z['at']
    P = S.fold(lambda j: V[j].astype(np.float32) / 4, fr, V.shape[2:], lift=True)
    for a, (spec, c0) in RULES.items():
        X = floor(P, fr, z['line'], c0) if c0 else P
        g = S.green(S.finish(X, S.bands(X, spec)).numpy())
        R[a].append(float(g[y - 4:y + 5, x - 4:x + 5].mean()))
for a, v in R.items():
    print('%-18s' % a, ' '.join('%14.0f' % q for q in v), ' faults left (over 1.5 x default): %d' % sum(q > 1.5 * d for q, d in zip(v, R['default'])))
print('%d capsules x %d rules in %.1f s; %.1f MB on the disk' % (len(F), len(RULES), time.time() - t0, sum(pathlib.Path(f).stat().st_size for f in F) / 1e6))
