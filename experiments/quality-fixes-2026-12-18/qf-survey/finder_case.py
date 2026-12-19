"""Lane qf-survey: one planned survey's long-only positions and their gaps (the planner's `survey_grid_with`
ported; Rust's round is half away from zero), and the dense run the reader's finder takes at each step.

    python -I finder_case.py W SEEDED(0|1) K SPAN FRAC OFF
"""
import math
import sys

W, seeded, K, span, frac, off = float(sys.argv[1]), sys.argv[2] == '1', float(sys.argv[3]), float(sys.argv[4]), \
    float(sys.argv[5]), float(sys.argv[6])
rnd = lambda x: math.floor(x + 0.5)
if seeded:
    count, s = 55, max(W / (3 * 1.5), 4)
else:
    count, s = 41, max(W / 4, 4)
r0, r1 = 40000.0, 40000.0 + span
busiest = rnd(r0 + frac * span) + off
g = K * W
lo, hi = r0 - 3 * g, r1 + 2 * g
n = max(math.ceil((hi - lo) / g), 1) + 1
taken = set()
for i in range(n):
    p = rnd(lo + g * i)
    taken.add((p, 0))
    if i % 2 == 0 or i + 1 == n:
        taken.add((p, 1))
start = busiest - s * (count - 1) / 2
cl = sorted({rnd(start + s * i) for i in range(count)})
for p in cl:
    taken.add((p, 0))
by = {}
for p, k in taken:
    by.setdefault(p, set()).add(k)
singles = sorted(p for p, k in by.items() if k == {0})
inside = [p for p in singles if cl[0] - 3 * s <= p <= cl[-1] + 3 * s]
gaps = [b - a for a, b in zip(inside, inside[1:])]
print(f'cluster {count} x {s:.2f} from {cl[0]} to {cl[-1]}; singles near it {len(inside)}')
print('gaps', gaps)
print('grid near:', [p for p in sorted(by) if cl[0] <= p <= cl[-1] and p not in cl], 'pairs on cluster:',
      [p for p in cl if by[p] == {0, 1}])
