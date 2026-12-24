"""Light moved along the form of a matte or half-matte animal: gains only, no light is added.

    python moved.py NAME EV [SCALE]          captured, even, and four chosen lamps, 1/4 size overview
    python moved.py NAME EV SCALE whole      captured, even, low light from the left, at 1/2
    python moved.py NAME EV SCALE count      ground pixels over 0 in the three, and the spread of the local light in stops
    python moved.py NAME EV SCALE X Y        the same three, native 400 px (upright master px)"""
import json
import sys

import numpy as np
from scipy import ndimage as nd

from kit import OUT, cv2, row, save, show, small
from scene import Scene

LAMPS = dict(low_left=([(74, 165, 1, .2)], .05), low_head=([(74, 90, 1, .2)], .05), high_soft=([(35, 120, 1, .4)], .25), two_rims=([(80, 178, .8, .2), (80, 2, .8, .2)], .03))


def even(s, level=1.0, over=1.0):
    return s.light * s.even(level, over=over) * s.matte()


if __name__ == '__main__':
    name, ev = sys.argv[1], float(sys.argv[2])
    s = Scene(name, lam=8.0, **({'scale': float(sys.argv[3])} if len(sys.argv) > 3 else {}))
    three = lambda s: [s.light * s.matte(), even(s), even(s) * s.lit(*LAMPS['low_left'])]      # noqa: E731
    if sys.argv[4:] == ['count']:
        g = cv2.resize((~nd.binary_dilation(s.m, iterations=3)).astype(np.uint8), s.shape[::-1], interpolation=cv2.INTER_NEAREST) > 0
        P, G = s.present(), cv2.resize(np.log2(s.even(over=1.0))[..., 0], s.m.shape[::-1], interpolation=cv2.INTER_AREA)
        res = dict(ground_pixels=int(g.sum()), over_0=[int((v[g] > 0).any(-1).sum()) for v in three(s)],
                   spread_stops_p10_p90=[float(np.ptp(np.percentile(q[s.m], [10, 90]))) for q in (P, P + G)])
        print(res)
        json.dump(res, open(f'moved-{name}.json', 'w'), indent=1)
        sys.exit()
    if len(sys.argv) == 5:
        a = s.at(2)
        save(f'{OUT}/moved-{name}-three.jpg', row([small(show(v, ev), 1800) for v in three(a)]))
        sys.exit()
    if len(sys.argv) == 6:
        x, y = int(sys.argv[4]), int(sys.argv[5])
        a = s.at(1, (x, y, 400, 400))
        save(f'{OUT}/moved-{name}-{x}-{y}.png', row([show(v, ev)[a.cut] for v in three(a)]))
        sys.exit()
    e = even(s)
    q = [s.light * s.matte(), e] + [e * s.lit(*v) for v in LAMPS.values()]
    q = [small(show(a, ev), 1000) for a in q]
    save(f'{OUT}/moved-{name}.jpg', np.vstack([row(q[:3]), row(q[3:])]))
