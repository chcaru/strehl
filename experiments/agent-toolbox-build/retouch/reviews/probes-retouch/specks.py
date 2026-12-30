"""Black dots on the rim of a moved limb, seen on the sheets of gate3.py. Counted: px of value 0 that lie inside a limb that was drawn over a trunk or over black, 1 px and more inside its true edge (cover over .99 of a limb 1 px thinner), and how many neighbours of each are lit.
Fixed before the first run: the turns, and that the untouched picture is counted the same way beside it. A lit limb has no px of 0 there."""
import cv2
import made as M
import numpy as np
from made import A, B, bench, retouch, turned

F = bench.field
for which, p in (('a', A), ('b', B)):
    a, _ = M.picture(('trunk', which))
    file = M.save(a)
    part = lambda wide: F(file, 'body', dict(trunk=dict(points=M.egg(), edge=2), x=dict(points=M.round_(p, wide), hangs_on='trunk', joints=p, edge=2)))['x']
    dark = lambda v, at: (v[..., :3].max(-1) == 0) & (M.limb(at, 14) > .99)
    print(which, 'as it was:', int(dark(a, p).sum()))
    for wide in (14, 16):
        for d in (0, 6, 13, 25):
            for name, to in (('root', turned(p, *([d] * (len(p) - 1)))), ('inner', turned(p, *([0] + [d] * (len(p) - 2)))), ('7.3 px to the right', p + (7.3, 0))):
                if d == 0 and name != '7.3 px to the right' or d and name == '7.3 px to the right':
                    continue
                try:
                    r = retouch(file, part(wide), joints=to, out=M.new(), why='x')
                except ValueError as no:
                    print(which, wide, name, d, 'refused:', str(no)[:60])
                    continue
                b = M.read(r)
                k = dark(b, to)
                lit = cv2.filter2D(np.uint8(b.max(-1) > 257 * 20), -1, np.ones((3, 3)))[k]
                print(f'{which} named {wide} wide, {name} by {d}: {int(k.sum())} black px inside the limb, {int((lit >= 5).sum())} of them with 5 lit neighbours or more; their marks {np.unique(r.marks[k]).tolist()}', flush=True)
                if k.sum() and which == 'a' and wide == 14 and name == 'inner' and d == 13:
                    y, x = np.argwhere(k)[len(np.argwhere(k)) // 2]
                    M.sheet('specks', [M.crop(b, x, y, 40, 6)])
