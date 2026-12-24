"""Small real things: the light the floor leaves of each, on finished masters. The things are those the review of the earlier floor (qf-finewinners) sorted
by eye as real, on eight captures, 51 and 8 of them.

    python -B real.py <tag>:<default>,<rule>,<floor> ...        light

The master's green channel over 12 x 12 picture px at the thing's place; only shares of light are compared. `kept` = floor over the lesser of rule and default. Controls: the rule's own master with
the place darkened by 15 % (must be found), and the earlier floor's replay, read the same way (the record says 0.41 and 0.60 at the two scales).
"""
import pathlib
import sys

import numpy as np
import tifffile

R = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-finewinners/experiments/quality-fixes-2026-12-18/reviews/qf-finewinners')
O = pathlib.Path('C:/strehl-scratch/impl/qf-review-finewinners')
sys.path.insert(0, str(R / 'scripts'))
sys.dont_write_bytecode = True


def labels(name, keyfile):
    mine = {int(n): s.split()[0] for s in open(R / 'scripts' / name) if s[0] != '#' for n in s.split()[1:]}
    for s in open(R / 'tables' / keyfile):
        i, t, arm, at, *_ = s.split()
        if mine.get(int(i)) == 'R':
            yield keyfile[:5].strip('-'), int(i), t[:-1], int(t[-1]), *map(int, at.split(','))


T = [*labels('sort2.txt', 'blind-key.txt'), *labels('sort-unseen.txt', 'unseen-key.txt')]
M = {q.split(':', 1)[0]: [tifffile.memmap(f, mode='r') for f in q.split(':', 1)[1].split(',')] for q in sys.argv[1:]}
at = lambda m, x, y: np.asarray(m[y - 6:y + 6, x - 6:x + 6, 1], np.float64).mean() * 15872  # noqa: E731
got = []
for kind, i, tag, r, x, y in T:
    if tag not in M:
        continue
    d, u, f = (at(m, x, y) for m in M[tag])
    got.append((f / max(min(d, u), 1e-9), f / u, d, u, f, kind, i, tag, x, y))
got.sort()
v, w = np.array([g[0] for g in got]), np.array([g[1] for g in got])
print('things %d (%s); kept of the lesser of rule and default: least %.2f, median %.2f, under 0.90: %d, under 0.70: %d | of the rule\'s light: least %.2f, under 0.90: %d, under 0.70: %d' % (
    len(got), ', '.join('%s %d' % (t, sum(g[7] == t for g in got)) for t in M), v.min(), np.median(v), (v < .9).sum(), (v < .7).sum(), w.min(), (w < .9).sum(), (w < .7).sum()))
for g in sorted(got, key=lambda g: g[1])[:12]:
    print('   %s %d %s %d,%d: default %.0f, rule %.0f, floor %.0f DN; of the rule %.2f, of the lesser %.2f' % (g[5], g[6], g[7], g[8], g[9], *g[2:5], g[1], g[0]))
for g in got:
    if g[7] == 'weevil' and (g[8], g[9]) in ((6280, 1064), (6108, 1118)):
        print('   SCALE %d,%d: default %.0f, rule %.0f, floor %.0f DN; of the rule %.2f, of the lesser %.2f' % (g[8], g[9], *g[2:5], g[1], g[0]))
print('   control, 15 % darker at every place: found', sum(.85 * g[3] / max(min(g[2], g[3]), 1e-9) < .9 for g in got), 'of', len(got))
import rv  # noqa: E402
for x, y in ((6280, 1064), (6108, 1118)):
    X, Y, _, _ = rv.look.RECTS['weevil'][1]
    a, b, c = (np.load(O / 'out' / ('weevil1-%s.npy' % n), mmap_mode='r')[y // 2 - Y - 3:y // 2 - Y + 3, x // 2 - X - 3:x // 2 - X + 3].mean() for n in ('today', 'haze', 'haze_c.03'))
    print('   control, the earlier floor in its replay at %d,%d: today %.0f, rule %.0f, its floor %.0f DN: %.2f' % (x, y, a, b, c, c / b))
