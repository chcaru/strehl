"""alt.py: clock2.py once more with a smaller most for one piece. Numbers alone."""
import random
import clock2 as c
print('\n--- the same, with 5e8 steps in a piece at most')
for most in (2_000_000_000, 500_000_000):
    c.MOST = most
    for work, rate in ((4000, 4e-10), (4000, 1.5e-12), (250, 1.5e-12), (20, 1.5e-12)):
        for other in (0., .3):
            rng = random.Random(5); r = [c.plane(12 * 1296 * 1296, work, rate, other, rng) for _ in range(5)]
            print(f'{most:.0e} steps, {work} steps a sample at {rate:.1e} s, others up to {other} s: longest piece {max(a[4] for a in r):.3f} s, wall {max(a[3] for a in r):.1f} s a plane, {", ".join(sorted({a[0] for a in r}))}')
