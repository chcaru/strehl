"""Review qf-restack: are the dragonfly's red dots in the RAWs?

    python -I reddots.py <dump dir> <groups.json> [--control]

--control reads ten places of the same box chosen at random away from the dots (the null: what the reading gives
where the fresh file shows no red dot).

For each dot (master coordinates, listed below) and each base group's four members, the quad (2 x 2 photosites,
the CFA as recorded, no alignment applied) at the dot and its white-balanced R / G against the median R / G of
the 7 x 7 quads around it. A red dot that the scene holds is redder than its surround in all four members of the
groups that see it in focus. The frame placement moves a point by up to a few photosites across the stack, so the
reading takes the reddest quad within +-3 quads of the dot in each frame and reports the groups with the largest
excess, with the excess in each member.
"""
import json
import pathlib
import re
import sys

import numpy as np

DOTS = [(6480, 1669), (6491, 1672), (6523, 1687), (6555, 1696), (6576, 1696)]
if '--control' in sys.argv:
    rng = np.random.default_rng(7)
    ctl = []
    while len(ctl) < 10:
        x, y = int(rng.integers(6460, 6580)), int(rng.integers(1650, 1706))
        if min(abs(x - a) + abs(y - b) for a, b in DOTS) > 12:
            ctl.append((x, y))
    DOTS = ctl
d = pathlib.Path(sys.argv[1])
facts = {f['frame']: f for f in (json.loads(line) for line in open(d / 'facts.jsonl', encoding='utf-8'))}
groups = json.load(open(sys.argv[2], encoding='utf-8'))['groups']
num = lambda name: int(re.search(r'(\d+)\.ARW', name).group(1))  # noqa: E731
f0 = next(iter(facts.values()))
x0, y0, w, h = f0['region']
wb = np.array(f0['wb_gains'])


def quads(n):
    name = 'frame-%06d.ARW.straw' % n
    a = np.fromfile(d / (name.replace('.ARW.straw', '') + '.u16'), '<u2').reshape(h, w).astype(np.float64)
    a -= facts[name]['black']
    q = np.stack([a[0::2, 0::2], 0.5 * (a[0::2, 1::2] + a[1::2, 0::2]), a[1::2, 1::2]], -1) * wb
    pin = (a >= 16381 - facts[name]['black']).reshape(h // 2, 2, w // 2, 2).any((1, 3))
    return q, pin


for dx, dy in DOTS:
    qx, qy = (dx - x0) // 2, (dy - y0) // 2
    best = []
    for g in groups:
        m1 = num(g['member1'])
        ex = []
        for k in range(4):
            q, pin = quads(m1 + k)
            rg = q[..., 0] / np.maximum(q[..., 1], 1)
            ys, xs = slice(max(0, qy - 3), qy + 4), slice(max(0, qx - 3), qx + 4)
            local = rg[ys, xs]
            sur = np.median(rg[max(0, qy - 7):qy + 8, max(0, qx - 7):qx + 8])
            iy, ix = np.unravel_index(np.argmax(local), local.shape)
            yy, xx = ys.start + iy, xs.start + ix
            ex.append((float(local[iy, ix] / max(sur, 1e-3)), float(q[yy, xx, 0]), float(q[yy, xx, 1]),
                       float(q[yy, xx, 2]), bool(pin[yy, xx])))
        best.append((min(e[0] for e in ex), g['plane'], m1, ex))
    best.sort(reverse=True)
    print('dot (%d, %d): groups whose four members all show the reddest quad near it' % (dx, dy))
    for mn, plane, m1, ex in best[:3]:
        print('  plane %3d (member 1 frame %d): excess R/G over surround per member %s; member 1 quad R %.0f G %.0f '
              'B %.0f pinned %s' % (plane, m1, ' '.join('%.1f' % e[0] for e in ex), ex[0][1], ex[0][2], ex[0][3],
                                    ex[0][4]))
