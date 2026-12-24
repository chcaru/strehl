"""How soon a good patch reaches the line, by its stake.   python -B stake.py

Exact chances, no simulation, by the method of the review's arithmetic.py. A pass multiplies the score by
1 + b, a failure by 1 - b. The line for wider use is 20. A patch that is right half the time gains nothing
on average, so by the bound of a fair game it reaches 20 in at most 5 % of cases, whatever b is. p: the
share of animals on which the patch is right. Animals are taken as independent, which five beetles from
one desk are not. Check: b = 0.9 must give the review's own figures (0.46, 0.61, 0.78 at 80 %)."""
from math import ceil, log


def reached(p, b, line, n):
    up, down = log(1 + b), log(1 - b)
    state, done = {(0, 0): 1.}, 0.
    for _ in range(n):
        new = {}
        for (s, f), q in state.items():
            for k, r in (((s + 1, f), p), ((s, f + 1), 1 - p)):
                if k[0] * up + k[1] * down >= log(line):
                    done += q * r
                else:
                    new[k] = new.get(k, 0) + q * r
        state = new
    return done


for b in (.9, .6, .5):
    up, down = log(1 + b), log(1 - b)
    print('stake %.1f: pass x %.1f, failure x %.1f; passes in a row to 20: %d; falls on average under %.0f %%' % (
        b, 1 + b, 1 - b, ceil(log(20) / up), 100 * -down / (up - down)))
    for p in (.5, .7, .8, .9, .95):
        print('  right on %3.0f %%   reached 20 within 10, 20, 50 animals: %.2f %.2f %.2f' % (
            100 * p, *(reached(p, b, 20, n) for n in (10, 20, 50))))
