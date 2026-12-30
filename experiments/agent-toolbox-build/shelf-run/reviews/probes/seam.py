"""Straight steps, one px wide and 8 px long or more, that a run brought: all of the step lies between two neighbours.

    python seam.py RUNS NAME ...        RUNS: the folder of places.py
"""
import os, sys
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
import numpy as np
def code(v, top): v = np.clip(np.nan_to_num(v)/top, 0, 1); return np.where(v <= .0031308, v*12.92, 1.055*np.maximum(v, 1e-9)**(1/2.4)-.055)*255
for run in sys.argv[2:]:
    a, b = (np.load(f'{sys.argv[1]}/{run}/{f}.npy') for f in ('before','after'))
    top = np.percentile(a[::4, ::4], 99.5); d = (code(b, top)-code(a, top)).mean(-1)
    print(run, a.shape)
    for t, name in ((0, 'column'), (1, 'row')):
        v = d.T if t else d
        s = np.zeros_like(v); s[:, 1:] = v[:, 1:]-v[:, :-1]
        side = np.maximum(np.abs(np.roll(s, 1, 1)), np.abs(np.roll(s, -1, 1)))
        hit = (np.abs(s) > 4) & (np.abs(s) > 3*side)            # all of the step between two neighbours
        best = []
        for x in range(4, v.shape[1]-4):
            h = np.concatenate([[0], hit[:, x].astype(int), [0]]); e = np.diff(h); st, en = np.where(e == 1)[0], np.where(e == -1)[0]
            for p, q in zip(st, en):
                if q-p >= 8: best.append((q-p, x, p, q, round(float(np.abs(s[p:q, x]).mean()), 1)))
        best.sort(reverse=True); print(' ', name, 'steps of 8 px or more in one line:', len(best), [(f'{name} {x}', f'{p}..{q}', c) for _, x, p, q, c in best[:8]])
