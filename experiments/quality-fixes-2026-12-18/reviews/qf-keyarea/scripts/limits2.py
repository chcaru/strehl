"""Second look: can the table of timings.py miss a slower build? Made-up samples only; nothing is started and nothing is timed.
Each case makes one thing worse and asks the author's own judge() what it says."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/qf-keyarea')
import timings as T
base = T.made_up()
C0 = T.cells(base); ONE = C0[(5, 'first-keep')]['s'] - C0[(3, 'edit-off')]['s']
print('one pair of maps in the made-up samples: %.2f s' % ONE)
def ask(what, n, change):
    rows = [dict(r) for r in base]; at = {}
    for r in rows:
        i = at.get((r['timing'], r['arm']), 0); at[(r['timing'], r['arm'])] = i + 1; change(r, i)
    bad = [w for m, w, b in T.table(rows, {}, T.planned)[1] if b and m == n]
    print('%-86s %s' % (what, 'CAUGHT: ' + '; '.join(bad) if bad else 'NOT CAUGHT'))
def slower(n, arm, f, only=lambda i: True):
    def g(r, i):
        if (r['timing'], r['arm']) == (n, arm) and only(i): r['seconds'] = f(r['seconds'])
    return g
for k, w in enumerate(('Key', 'Keep', 'Black')):
    ask('3: choosing %s takes 5 times as long, the other two do not' % w, 3, slower(3, 'switch', lambda s: 5 * s, lambda i, k=k: i % 3 == k))
ask('3: all three take 1.5 times as long', 3, slower(3, 'switch', lambda s: 1.5 * s))
ask('10: opening one of the two photographs takes twice as long (areas file absent)', 10, slower(10, 'photos-off', lambda s: 2 * s, lambda i: i % 2 == 0))
ask('2: a moved corner with Keep builds a pair of maps again each time', 2, slower(2, 'corner-keep', lambda s: s + ONE))
ask('9: the marks with Keep build a pair of maps again each time', 9, slower(9, 'clip-keep', lambda s: s + ONE))
ask('2: a lasso takes 10 times as long', 2, slower(2, 'lasso', lambda s: 10 * s))
ask('6: a new strength with Keep builds a third pair', 6, slower(6, 'strength-keep', lambda s: s + ONE))
ask('10: a change of photograph with Keep builds a third pair', 10, slower(10, 'photos-keep', lambda s: s + ONE))
