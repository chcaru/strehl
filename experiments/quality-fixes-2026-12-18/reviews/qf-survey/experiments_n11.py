"""Reviewer qf-review-survey: the reader's width on night 11's survey under variations (see replay_step.py).

    python -I experiments_n11.py DUMP_JSON
"""
import random
import statistics
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from replay_step import Data, fmt

D = Data(sys.argv[1])
longs = [int(x) for x in D.longs]
dense = [int(x) for x in D.dense]
core = set(range(60_882, 61_099, 9))
grid = [f for f in longs if f not in core or (f - 53_947) % 45 == 0]
print('longs', len(longs), 'dense', len(dense), 'grid-only longs', len(grid))


def summary(rs):
    ws = [r['width'] for r in rs if r['width'] is not None]
    steps = [r['step'] for r in rs if r['step'] is not None]
    none = sum(r['width'] is None for r in rs)
    low = sum(r['width_low'] for r in rs)
    if not ws:
        return f'all None ({none})'
    return (f'width median {statistics.median(ws):.1f} min {min(ws):.1f} max {max(ws):.1f}; step '
            f'{min(steps)}..{max(steps)} (median {statistics.median(steps)}); None {none}, low {low} of {len(rs)}')


print('\n# E0 the reader as built (cluster, then the fall-back) and without the fall-back')
print('lane reader     :', fmt(D.reader(dense, longs)), D.reader(dense, longs)['source'])
print('no fall-back    :', fmt(D.reader(dense, longs, fallback=False)))
print('every long      :', fmt(D.step(longs)))
print('grid only (45)  :', fmt(D.step(grid)))

print('\n# E1 frames dropped at random from the survey (the lane reader; 60 trials each)')
rng = random.Random(20261218)
for frac in (0.1, 0.25, 0.5):
    rs = []
    for _ in range(60):
        keep = sorted(f for f in longs if rng.random() >= frac)
        kd = [f for f in dense if f in set(keep)]
        rs.append(D.reader(kd, keep) if len(kd) >= 5 else D.step(keep))
    print(f'drop {int(frac * 100):2d} %:', summary(rs))
print('every 2nd long kept:', fmt(D.step(longs[::2])), '| other half:', fmt(D.step(longs[1::2])))
print('every 3rd long kept:', fmt(D.step(longs[::3])))

print('\n# E2 the grid alone, thinned (the fall-back on a coarse grid: no cluster frames)')
for k in (1, 2, 3, 4, 5, 6):
    rs = [D.step(grid[ph::k]) for ph in range(k)]
    print(f'grid every {k} ({45 * k} units, {126 / (45 * k):.2f} frames a width):', summary(rs),
          '|', ' '.join('%.0f' % r['width'] if r['width'] else 'None' for r in rs))

print('\n# E3 a "cluster" = every long inside a window centred on the busiest 60,990 (the core at 9, the grid at 45)')
for span in (90, 120, 160, 216, 300, 400, 500, 600, 750, 907, 1200, 1800):
    sub = [f for f in longs if abs(f - 60_990) <= span / 2]
    r = D.reader(sub, longs)
    a = D.step(sub)
    print(f'span {span:5d}: cluster alone {fmt(a)}\n            reader -> {r["source"]}: '
          f'{"%.1f" % r["width"] if r["width"] else "None"} step {r["step"]}')

print('\n# E3b the 9-unit core only, shortened (a cluster too short to bracket a peak)')
for n in (6, 9, 12, 16, 20, 25):
    mid = len(dense) // 2
    sub = dense[max(0, mid - n // 2): mid - n // 2 + n]
    a = D.step(sub)
    r = D.reader(sub, longs)
    r2 = D.reader(sub, longs, fallback_on_none=True)
    print(f'{n:2d} core shots ({sub[-1] - sub[0]} units): cluster {fmt(a)}\n'
          f'     lane reader -> {r["source"]} {"%.1f" % r["width"] if r["width"] else "None"};'
          f' with fall-back on None -> {"%.1f" % r2["width"] if r2["width"] else "None"}')

print('\n# E4 the cluster placed elsewhere: grid-only windows of 600 (4.8 x 126) and 907 units (the banded cluster)')
for span in (600, 907):
    for c in range(54_500, 62_101, 500):
        sub = [f for f in grid if abs(f - c) <= span / 2]
        if len(sub) < 5:
            continue
        a = D.step(sub)
        print(f'span {span} at {c}: {fmt(a)}')
