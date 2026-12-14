"""Find 400 px windows where the finish turns orange-gold hues most (lane screen-rest, D3).

  python d3find.py <tag> [n]
"""
import sys

import numpy as np

import d3hue
import sr

tag = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
m = d3hue.master(tag)
o = sr.load(tag, 'full')
st = 8
a = d3hue.oklab(np.asarray(m[::st, ::st], np.float64))
b = d3hue.oklab(d3hue.out_lin(o[::st, ::st]))
hs = d3hue.hue(a) % 360
d = (d3hue.hue(b) - d3hue.hue(a) + 180) % 360 - 180
ok = (d3hue.chroma(a) / np.maximum(a[..., 0], 1e-6) > 0.08) & (d3hue.chroma(b) > 0.02) & (hs >= 45) & (hs < 100)
score = (ok & (np.abs(d) > 5)).astype(float)
w = 400 // st
H, W = score.shape
best = []
for y in range(0, H - w, w // 2):
    for x in range(0, W - w, w // 2):
        best.append((score[y:y + w, x:x + w].sum(), x * st, y * st))
best.sort(reverse=True)
taken = []
for s, x, y in best:
    if all(abs(x - tx) >= 400 or abs(y - ty) >= 400 for tx, ty in taken):
        taken.append((x, y))
        print(tag, 'x', x, 'y', y, 'turned px (of 2500)', int(s))
    if len(taken) >= n:
        break
