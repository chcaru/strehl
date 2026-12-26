"""What the kept planes hold at a place, in red, green and blue, and what each arm makes of it.
    python -B holds.py <subject> <x,y> [disc radius in px] [first plane] [last plane]
A plane's DN (green the mean of its two sites), the middle over the disc; each arm's light in the same unit is not the same colour space, so both are told as red and blue over green. The merge's own light, before colour and restoration, is told where a fold left it."""
from fin import *

name, at, *more = sys.argv[1:]
x, y = map(int, at.split(','))
r, lo, hi = (int(v) for v in (*more, 5, 0, 999)[:3]) if len(more) < 3 else map(int, more)
i, j = where(name, x, y)
_, _, W, H = head(name)['rect']
disc = np.hypot(*np.ogrid[-(i // 2):H - i // 2, -(j // 2):W - j // 2]) <= r / 2
full = np.hypot(*np.ogrid[-i:2 * H - i, -j:2 * W - j]) <= r
tell = lambda c: 'green %5.0f, red/green %.2f, blue/green %.2f' % (c[1], c[0] / max(c[1], 1e-9), c[2] / max(c[1], 1e-9))
print('%s %d,%d, disc of %d px' % (name, x, y, r))
for q, v in planes(name):
    if lo <= q <= hi:
        print('  plane %3d: %s' % (q, tell([np.median(v[0][disc]), np.median(.5 * (v[1] + v[2])[disc]), np.median(v[3][disc])])))
for a in ARMS[name]:
    c = arm(name, a)[full]
    print('  %-16s %s' % (a, tell(np.median(c, 0) * 14848)))
