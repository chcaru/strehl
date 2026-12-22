"""The finish lane's places on any masters (3 px disc's box, as flakelight.py): master green as it reads it, and camera green. python places.py master..."""
import sys, pathlib, numpy as np, tifffile
from prof import C
P = ((3310, 5075, .875, .875), (3265, 5030, .738, .740), (3250, 5115, .592, .576), (3260, 5170, .655, .649), (3245, 5145, .538, .525), (3290, 5050, .995, 1.176), (7300, 900, .056, .056), (5648, 4850, .257, .256), (2100, 1250, .407, .404), (4700, 1500, .009, .009))
print('%-14s' % 'raw 0.6 s x10', *('%12.3f ' % p[3] for p in P))
for f in sys.argv[1:]:
    m = tifffile.memmap(f, mode='r'); r = []
    for x, y, *_ in P:
        q = np.asarray(m[y-3:y+4, x-3:x+4]).astype(float).mean((0, 1)); r.append((q[1], (C @ q)[1]))
    print('%-14s' % pathlib.Path(f).parent.name, *('%6.3f/%.3f ' % v for v in r))
