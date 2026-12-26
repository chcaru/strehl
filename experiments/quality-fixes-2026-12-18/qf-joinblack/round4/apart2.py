"""How far apart two arms are, as the finished light is shown: the root of the light with its top at 255, largest channel, 60 px from the window's sides left out.
    python -B apart2.py"""
from fin import *
for name in ('dragonfly', 'beetle', 'scarab'):
    for a, b in (('room', 'today'), ('room, no layer', 'today, no layer'), ('rule', 'today'), ('bounded', 'rule'), ('bounded', 'today')):
        u, v = (np.clip(up(arm(name, k)), 0, 1)[60:-60, 60:-60] ** (1 / 2.2) * 255 for k in (a, b))
        d = np.abs(u - v).max(2)
        i, j = np.unravel_index(d.argmax(), d.shape)
        X, Y = corner(name)
        print('%-9s %s against %s: over 1 of 255 at %.4f %% of the px, over 5 at %.4f %%, over 25 at %.4f %%; most %.1f at %d,%d' % (name, a, b, *(100 * (d > t).mean() for t in (1, 5, 25)), d.max(), X + 60 + j, Y + 60 + i), flush=True)
