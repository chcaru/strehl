"""A bound of 1, 2 or 4 in the copy, at the veils of today that the rule takes away and at the places where `bounded` adds one in the engine: median green over 9 sites, DN. The rule's own light is the goal at the first kind.
    python -B looser.py"""
from sim import *
h = head('dragonfly')
arms = ('today', 'rule', 'room24', 'cap1', 'cap2', 'cap3', 'cap4')
V = {a: np.load(OUT / ('dragonfly-%s.npy' % a))[..., 1] for a in arms}
print('%-24s' % 'place', ' '.join('%7s' % a for a in arms))
for word, d in (('today\'s veil', ((1779, 3456), (2635, 2978), (2699, 3392), (2702, 3285), (2701, 3239), (2123, 4670), (2676, 3144), (2130, 4053), (2674, 2587), (1799, 4149), (1773, 3514))), ('added by bounded', ((2784, 3266), (2777, 3206), (1817, 5557)))):
    for x, y in d:
        i, j = where(h, x, y)
        print('%-16s %d,%d' % (word, x, y), ' '.join('%7.0f' % np.median(V[a][i - 1:i + 2, j - 1:j + 2]) for a in arms))
