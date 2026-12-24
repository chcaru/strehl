"""Question 1: the colour the neighbours' excess is brought to.   python ratio.py NAME=GLINTS.npz,SCAN.npz ...

The program brings what the touching photosites show to the site's colour by the ratio of the two SURROUNDINGS. Light has its own colour: a lamp's white glint on green skin gives a red photosite far more
over its dim red surroundings than that ratio allows its green neighbours to say. Tried here on the author's samples of every place that stood out in a sampled group (9 x 9, four shots): the program's
share, and the share with the ratio held at the lamp's own colour at the least (R/G 0.49, B/G 0.35, so G/R 2.04, G/B 2.86: the author's own figures, `lamp` in the tests).
Light: places over 60 DN in ONE of the eight groups. Hot: places in five or more. Printed: the part of the light that reads under a quarter, and the hot places whose median share is over it."""
import sys

import numpy as np

import common  # noqa: F401  the memory stop

RB = [(-2, -2), (-2, 0), (-2, 2), (0, -2), (0, 2), (2, -2), (2, 0), (2, 2)]
GR = [(-1, -1), (-1, 1), (1, -1), (1, 1), (-2, 0), (2, 0), (0, -2), (0, 2)]
FAR = [(y, x) for y in range(-3, 4) for x in range(-3, 4) if 4 <= y * y + x * x <= 9 and (y + x) % 2]
TOUCH = [(0, -1), (0, 1), (-1, 0), (1, 0)]
R0, G, CLIP = 1.334, .404, .95 * (15360 - 512)
for a in sys.argv[1:]:
    name, f = a.split('=')
    f, s = f.split(',')
    p, z = np.load(f)['p'], np.load(s)
    r = z['rows']
    x, y = r[:, 1].astype(int), r[:, 2].astype(int)
    ok = (x > 3) & (y > 3) & (x < 9500) & (y < 6332)
    n = z['count'][np.searchsorted(z['key'], y.astype(np.int64) * 9504 + x)]
    m = p.astype(np.float32).mean(1)
    at = lambda v, o: v[:, 4 + o[0], 4 + o[1]]      # noqa: E731
    green = (x + y) % 2 == 1
    red = (y % 2 == 0) & (x % 2 == 0)
    ring = np.where(green, np.median([at(m, o) for o in GR], 0), np.median([at(m, o) for o in RB], 0))
    own = m[:, 4, 4] - ring
    clip = np.zeros(len(p), bool)
    t = p.max(1)
    for o in FAR + TOUCH + [(0, 0)]:
        clip |= at(t, o) >= CLIP
    clip |= np.where(green, np.max([at(t, o) for o in GR], 0), np.max([at(t, o) for o in RB], 0)) >= CLIP
    b, b2, n1, n2 = [], [], 0, 0
    for o in TOUCH:
        base = np.where(green, np.median([at(m, q) for q in FAR if (q[0] - o[0]) % 2 == 0], 0), np.median([at(m, q) for q in FAR], 0))
        k = (np.maximum(ring, 0) + R0) / (np.maximum(base, 0) + R0)
        # the touching photosite's colour: for a red or blue site green; for a green site red on one axis, blue on the other
        ty, tx = y + o[0], x + o[1]
        tred = (ty % 2 == 0) & (tx % 2 == 0)
        w = np.where(green, np.where(tred, 1 / .49, 1 / .35), np.where(red, .49, .35))
        e = at(m, o) - base
        b.append(e * k)
        b2.append(e * np.maximum(k, w))
        q = np.sqrt(R0 ** 2 + G * np.maximum(base, 0)) / 8
        n1, n2 = n1 + k * q, n2 + np.maximum(k, w) * q
    sh, sh2 = (np.median(v, 0) / own for v in (b, b2))
    can, can2 = .25 * own >= .7 * n1, .25 * own >= .7 * n2          # the program's own check that the four can show a quarter at all
    lt = ok & (n == 1) & ~clip & (own >= 60)
    print('== %s: light over 60 DN in one group, readable: %d' % (name, lt.sum()))
    for c, g in (('red', red & ~green), ('blue', ~red & ~green), ('green', green)):
        q = lt & g
        if q.sum():
            print('   %-5s %6d  under a quarter: by the surroundings %.1f %%, with the lamp as the least %.1f %%' % (c, q.sum(), 100 * (sh[q] < .25).mean(), 100 * (sh2[q] < .25).mean()))
    key = y.astype(np.int64) * 9504 + x
    h = ok & (n >= 5)
    u = np.unique(key[h])
    o = np.argsort(key[h], kind='stable')
    K, C, C2, V, V2, E = key[h][o], clip[h][o] | ~can[h][o], clip[h][o] | ~can2[h][o], sh[h][o], sh2[h][o], own[h][o]
    lost, lost2, unread, dark2, big, med = 0, 0, 0, 0, [], []
    for q in np.split(np.arange(len(K)), np.flatnonzero(np.diff(K)) + 1):
        v = q[~C[q]]
        if len(v) < 2:
            unread += 1
            continue
        v2 = q[~C2[q]]
        dark2 += len(v2) < 2
        if len(v2) < 2:
            continue
        lost += np.median(V[v]) > .25
        med.append(np.median(V[v]))
        lost2 += np.median(V2[v2]) > .25
        if np.median(V2[v2]) > .25:
            big.append((int(K[q[0]] % 9504), int(K[q[0]] // 9504), int(np.median(E[v])), round(float(np.median(V2[v2])), 2)))
    print('   places in five or more groups %d: unread %d; over a quarter by the surroundings %d, with the lamp as the least %d, and unread for noise with it %d %s' % (len(u), unread, lost, lost2, dark2, big[:12]))
    q = np.percentile(np.array(med), [0, 1, 50, 99, 99.9, 100])
    print('   their median shares: least %.3f, 1 %% %.3f, half %.3f, 99 %% %.3f, 99.9 %% %.3f, most %.3f' % tuple(q))
    lq = np.percentile(sh[lt], [2, 5, 10, 25, 50, 75])
    print('   the light: 2 %% %.2f, 5 %% %.2f, 10 %% %.2f, 25 %% %.2f, half %.2f, 75 %% %.2f; under 0.15 %.1f %%, under 0.10 %.1f %%' % (*lq, 100 * (sh[lt] < .15).mean(), 100 * (sh[lt] < .10).mean()))
