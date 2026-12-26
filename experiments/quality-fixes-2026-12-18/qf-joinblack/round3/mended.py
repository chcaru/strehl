"""Do the review's mends change an arm that was looked at? The rule's arms finished once more by the mended program, against the kept arrays.
    python -B mended.py <program>"""
from fin import *

with render.held('mended', 14):
    for name in ARMS:
        for a in ('today', 'rule alone', 'rule alone, layer off', 'round 2'):
            whose, sets = ARMS[name][a]
            v, _ = finish(name, whose[name], sets, on='card', tag='mended', program=sys.argv[1])
            print(name, '|', a, '| %d of %d values differ' % ((v != np.load(OUT / name / (slug(a) + '.npy'))).sum(), v.size), flush=True)
