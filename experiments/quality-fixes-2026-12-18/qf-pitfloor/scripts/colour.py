"""Is the colour of a filled pit floor the captured one?    python -B colour.py     light: reads the window of the black jewel beetle on the processor

Patches of 13 x 13 half-size px. Camera colour in DN and as red and blue over green: each plane from 8 before to 8 behind the referee's plane, today's fold, the least of all planes
(what the last clamp writes) and the least of the nine planes round the referee's plane (what the lower end held can write at worst). And which plane holds each colour's least."""
import json

import numpy as np

import fold

P = 'G:/strehl-work/qf-pitfloor/window/be/w0/'
W = json.load(open(P + 'window.json'))
A = np.load(P + 'planes.npy', mmap_mode='r')
F = np.load(P + 'fold-planes.npy')
best = json.load(open('G:/strehl-work/qf-pitfloor/stage/beP-depth.json'))['best']
C = [list(s) for s in fold.SLOTS]
for name, pit, ux, uy in (('P1 floor, upper', 'P1', 4955, 3560), ('P1 floor, lower', 'P1', 4956, 3597), ('P2 floor', 'P2', 4590, 3805), ('bright rim by P1', 'P1', 4995, 3575)):
    x, y = (9503 - uy - W['rect_px'][0]) // 2, (ux - W['rect_px'][1]) // 2
    c = np.s_[y - 6:y + 7, x - 6:x + 7]
    a = np.asarray(A[(slice(None), slice(0, 12)) + c])
    rgb = lambda v: np.array([np.median(v[s]) for s in C])      # noqa: E731
    say = lambda t, v: print('  %-34s %7.0f %7.0f %7.0f   %.2f %.2f' % (t, *v, v[0] / v[1], v[2] / v[1]))      # noqa: E731
    d = best[pit]
    print('%s, upright %d,%d, referee plane %d: red green blue, red/green blue/green' % (name, ux, uy, d))
    for j in range(max(d - 8, 0), min(d + 9, len(a)), 4):
        say('plane %d' % j, rgb(a[j]))
    say('today, as it left the card', rgb(F[(slice(None),) + c]))
    say('least of all planes', rgb(a.min(0)))
    say('least of planes %d to %d' % (d - 4, d + 4), rgb(a[max(d - 4, 0):d + 5].min(0)))
    q = a.argmin(0)
    print('  px at the least of all planes today: %.2f; plane of each colour\'s least, median: %s' % ((F[(slice(None),) + c] == a.min(0)).mean(), [int(np.median(q[s])) for s in C]))
