"""How large were the changes of taste.py, on the screen?   python taste-size.py STACK
Mean and 95th percentile of the change over the animal, in codes and in OKLab distance x 100."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit1'))
import hand                                                                                             # noqa: E402

p = hand.open_stack(sys.argv[1])
b = p.detail(60, 1.2).develop(exposure=1.4)
H = {'exposure .25': b.develop(exposure=1.65), 'exposure 1': b.develop(exposure=2.4), 'contrast .1': b.develop(contrast=1.2),
     'contrast .4': b.develop(contrast=1.5), 'detail60 x1.15': b.detail(60, 1.15), 'detail60 x1.8': b.detail(60, 1.8),
     'colour x1.08': b.colour(1.08), 'colour x1.35': b.colour(1.35), 'lamp .3': b.lamp(135, 45, .3), 'lamp 1.2': b.lamp(135, 45, 1.2)}
w = hand.Win(1800, 300, 6700, 4900, 8)
m = p.body.at(w)[..., 0] > .5
lin = lambda c: np.where(c / 255 <= .04045, c / 255 / 12.92, ((c / 255 + .055) / 1.055) ** 2.4).astype(np.float32)   # noqa: E731
A = b.shown.at(w)
for n, q in H.items():
    B = q.shown.at(w)
    d = np.abs(A - B).mean(-1)[m]
    e = 100 * np.linalg.norm(hand.oklab(lin(A)) - hand.oklab(lin(B)), axis=-1)[m]
    print('%-16s codes mean %5.1f p95 %5.1f   oklab mean %5.2f p95 %5.2f' % (n, d.mean(), np.percentile(d, 95), e.mean(), np.percentile(e, 95)))
