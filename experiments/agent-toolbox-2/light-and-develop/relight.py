"""Does the depth map's shape explain where the shell shines? And what would other lights show?

    python relight.py OUT.json OUT.png

Two lamp directions are read from the two reflections. Then: (1) brightness against the angle between a cell's mirror direction and the nearer lamp; (2) how well that
angle finds the brightest cells (area under the curve: 0.5 is chance), with the same shape turned head to tail and left to right as controls; (3) the colour of each
reflection. A shell mirrors a lamp from facets that halve the angle between lamp and lens, so one lamp shows one angle of the colour law. (4) A PREDICTED picture for other
lights: the measured lobe summed over the source. A prediction, never a photograph."""
import json
import sys

import cv2
import numpy as np
from scipy import ndimage as nd

import sources as cs
from shape import mirror, surface

s = surface(8)
r = mirror(s['n'])
e = s['elytra'] & nd.binary_erosion(s['body'], iterations=3)
L = nd.gaussian_filter(s['m'] @ [.2126, .7152, .0722], 1)
yy, xx = np.mgrid[:L.shape[0], :L.shape[1]]
half = {'left': xx < 208, 'right': xx >= 208}
res, lamps = {}, {}
for k, h in half.items():
    q = e & h
    w = np.where(q, np.maximum(L - np.percentile(L[q], 99), 0), 0)
    lab, n = nd.label(w > 0)
    big = 1 + np.argmax(nd.sum(w, lab, range(1, n + 1)))
    w = w * (lab == big)
    d = (w[..., None] * r).sum((0, 1)); d /= np.linalg.norm(d)
    lamps[k] = d
    c = (s['m'] * w[..., None]).sum((0, 1)); c /= c[1]
    res[k] = dict(off_axis=float(np.degrees(np.arccos(d[2]))), azimuth=float(np.degrees(np.arctan2(-d[1], d[0]))), incidence=float(np.degrees(np.arccos(d[2])) / 2), rgb_over_green=c.round(3).tolist(), blue_over_green=float(c[2]))
    print(k, res[k])
D = np.stack(list(lamps.values()))


def auc(score, q, bright):
    a = np.argsort(np.argsort(score[q])) / q.sum()
    b = bright[q]
    n = b.sum()
    return float((a[b].sum() - n * n / q.sum() / 2) / (n * (1 - n / q.sum())))


near = (r @ D.T).max(-1)
top = e & (L > np.percentile(L[e], 98))
# the core that fixed the lamps is left out of the test: only cells further than 60 cells (about 2.7 mm) from both cores are judged
core = np.zeros_like(e)
for k, h in half.items():
    q = e & h
    y, x = np.unravel_index(np.argmax(np.where(q, nd.gaussian_filter(L, 4), 0)), L.shape)
    core |= np.hypot(yy - y, xx - x) < 60
far = e & ~core
topfar = far & (L > np.percentile(L[far], 95))
res['auc'] = {'all': auc(near, e, top), 'away from the cores': auc(near, far, topfar)}
for name, f in {'shape turned left to right': lambda a: a[:, ::-1] * [-1, 1, 1], 'shape turned head to tail': lambda a: a[::-1] * [1, -1, 1]}.items():
    q = (mirror(f(s['n'])) @ D.T).max(-1)
    res['auc'][name] = [auc(q, e, top), auc(q, far, topfar)]
print(res['auc'])
ang = np.degrees(np.arccos(near.clip(-1, 1)))
bins = [0, 4, 8, 12, 16, 20, 25, 30, 40, 50, 70, 100]
lobe = [float(np.mean(L[e & (ang >= a) & (ang < b)])) if (e & (ang >= a) & (ang < b)).sum() > 30 else None for a, b in zip(bins, bins[1:])]
res['lobe'] = dict(bins=bins, mean_light=lobe)
print('mean light by angle to the nearer lamp', list(zip(bins, [None if v is None else round(v, 4) for v in lobe])))
base = lobe[-1]
mid = np.array([(a + b) / 2 for a, b in zip(bins, bins[1:])])
val = np.array([max((v or base) - base, 0) for v in lobe])
f = lambda c: np.interp(np.degrees(np.arccos(c.clip(-1, 1))), mid, val)      # noqa: E731
pics = []


def draw(v, col):
    return np.clip(v[..., None] * col, 0, 1) ** (1 / 2.2)


col = np.array([.12, 1.0, .75])
g = np.clip(s['m'] / .5, 0, 1) ** (1 / 2.2)
pics.append(g)
one = 1 / val.max()
for name in cs.SHOW:
    q = cs.src[name]
    q = q[:: max(1, len(q) // 600)]
    v = np.zeros(L.shape)
    for d in q:
        v += f(r @ d)
    dens = (4 * np.pi / (cs.solid(cs.src[name])) if len(q) > 4 else 1)
    v = v * one / len(q) if len(q) > 4 else v * one
    # each source gives the same brightness of its own surface: a mirror shows it at that level wherever its lobe is filled
    full = max(np.percentile(v[s['body']], 98), 1e-9)
    v = np.where(s['body'], v / full * .8 if len(q) > 4 else v, 0)
    pics.append(draw(v, col))
P = np.hstack([np.pad(p, ((0, 0), (0, 6), (0, 0)), constant_values=.5) for p in pics])
cv2.imwrite(sys.argv[2], (P[..., ::-1] * 255).astype(np.uint8))
json.dump(res, open(sys.argv[1], 'w'), indent=1)
