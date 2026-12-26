"""Why the rule loses fine lines beside bright light: how much of a place the hull holds at the least light of all planes, because the sizes put together fall below it.
    python -B floor.py"""
from sim import *
name = 'dragonfly'
h = head(name)
fold(name, {'today': today, 'rule': rule, 'bounded': room(cap(2), 24)})
for word, x, y in (('lost hair', 1844, 5569), ('beads', 2727, 2656), ('seam', 2745, 2831), ('hair', 1820, 5552), ('ridge', 3155, 4707), ('purple', 2392, 4741), ('veil', 2720, 3514)):
    i, j = where(h, x, y)
    print('%-9s %d,%d; share of 7 x 7 sites (14 px) held at the least light of all planes, and how far below it the sum of the sizes lies in the middle, DN: ' % (word, x, y),
          ' | '.join('%s %.2f %.0f' % (a, (f[i - 3:i + 4, j - 3:j + 4] < 0).mean(), np.median(f[i - 3:i + 4, j - 3:j + 4])) for a, f in FREE.items()))
E = 150
for word, x, y, r in (('the wing without drawing', 2960, 3570, 20),):
    i, j = where(h, x, y)
    print(word, x, y, {a: 'at the least %.2f' % (f[i - r:i + r, j - r:j + r] < 0).mean() for a, f in FREE.items()})
print('whole window, share of sites at the least light of all planes:', {a: '%.3f' % (f[E:-E, E:-E] < 0).mean() for a, f in FREE.items()})
