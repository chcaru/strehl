"""How much of the animal a light could show, and how little light each focus plane needs. From the depth map alone.

    python coverage.py OUT.json            SCALE=1.57 or 2.13 for the sensitivity runs; SMOOTH=8

A cell of the shell shows its colour when the direction it mirrors into the lens lies on a lit source, widened by the shell's own lobe (LOBE, half width, degrees; from the
two reflections that are there, relight.py). 1. Coverage by source. 2. The prescription: which patches of sky light the most shell. 3. Light scheduled with
focus: at each plane only the patches that the cells in focus on it need are on. Control: the same shell with its slopes dealt out at random over the depths."""
import json
import os
import sys

import numpy as np

from sources import B, LENS, ball, bz, free, src
from shape import SCALE, mirror, surface

LOBE = float(os.environ.get('LOBE', 7))
s = surface(float(os.environ.get('SMOOTH', 8)))
r = mirror(s['n'])
area = 1 / np.maximum(s['n'][..., 2], .2)
out = dict(scale=SCALE, lobe=LOBE)
deg = np.degrees
zen, az = deg(np.arccos(r[..., 2].clip(-1, 1))), deg(np.arctan2(-r[..., 1], r[..., 0]))


def seen(d, want):      # share of the wanted cells whose direction lies within LOBE of any lit direction in want (k, 3)
    c = np.full(len(d), -1.0)
    for i in range(0, len(want), 500):
        c = np.maximum(c, (d @ want[i:i + 500].T).max(1))
    return c > np.cos(np.radians(LOBE))


out['coverage'] = {}
for part in ('elytra', 'body'):
    e = s[part]
    d, w = r[e], np.ones(e.sum())
    for k, q in src.items():
        out['coverage'].setdefault(k, {})[part] = round(float(seen(d, q).mean()), 3)
for k, v in out['coverage'].items():
    print('%-52s wing cases %.2f  whole body %.2f' % (k, v['elytra'], v['body']))
e = s['elytra']
print('mirror directions of the wing cases: behind the lens %.3f, below the bench plane %.3f' % ((zen[e] < LENS).mean(), (zen[e] > 90).mean()))
# 2. prescription: greedy choice of round patches of 20 degrees radius
T = B[free & (bz < 110)]
d = r[e]
hit = d @ T.T > np.cos(np.radians(20))
left, pick = np.ones(len(d), bool), []
for _ in range(10):
    g = (hit & left[:, None]).sum(0)
    j = int(g.argmax())
    left &= ~hit[:, j]
    pick.append((round(float(deg(np.arccos(T[j, 2])))), round(float(deg(np.arctan2(-T[j, 1], T[j, 0])))), round(1 - float(left.mean()), 3)))
out['prescription'] = pick
print('patches of 20 degrees radius, best first (off the axis, azimuth from the right side anticlockwise, wing cases shown so far):', pick)
# 3. schedule
tiles = ball(260)
tz = deg(np.arccos(tiles[:, 2]))
tiles = tiles[(tz > LENS) & (tz < 110)]


def schedule(z, d, near=1.0):
    t = (d @ tiles.T).argmax(1)
    ok = (d @ tiles.T).max(1) > np.cos(np.radians(14))
    z, t = z[ok], t[ok]
    planes = np.arange(np.floor(z.min()), np.ceil(z.max()) + 1)
    on = np.array([[((np.abs(z - p) <= near) & (t == k)).sum() for k in range(len(tiles))] for p in planes])
    per = np.array([(t == k).sum() for k in range(len(tiles))])
    dist = np.abs(z[None] - planes[:, None])
    lit_all = lit_s = 0.
    for i, p in enumerate(planes):
        keep = on[i] > .01 * max(on[i].sum(), 1)
        far = dist[i] > 4
        lit_all += far.sum()
        lit_s += (far & keep[t]).sum()
    keep = on > .01 * np.maximum(on.sum(1, keepdims=True), 1)
    used = (per > 0).sum()
    return dict(planes=len(planes), patches=int(used), patches_a_plane=float(keep.sum(1).mean()), states=int(keep.sum()), all_states=int(len(planes) * used), kept_in_focus=float((on * keep).sum() / on.sum()), stray=float(lit_s / lit_all))


z = s['raw']
zz = s['z'] / SCALE
rng = np.random.default_rng(1)
i = rng.permutation(e.sum())
out['schedule'] = {'wing cases': schedule(zz[e], d), 'control, slopes dealt out at random': schedule(zz[e], d[i]), 'whole body': schedule(zz[s['body']], r[s['body']])}
for k, v in out['schedule'].items():
    print(k, {a: round(b, 3) for a, b in v.items()})
json.dump(out, open(sys.argv[1], 'w'), indent=1)
