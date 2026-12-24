"""How much of one wing's rib is left in the other wing's layer. Along each outline rib: light on the rib less the light 9 to 14 px beside it.
Control: the same line moved 45 px into the other wing's open field, where there is no rib."""
import numpy as np
from scipy import ndimage as nd

import masks as K
import look
import weave as W

A, B = [look.up(np.load(W.ROOT / 'render' / ('dragonfly-%s.npy' % k)))[..., 1] for k in 'AB']
st = W.Stack('dragonfly', __import__('wings').RECT)
h = A.shape[0]
A0, B0 = [look.up(np.load(W.ROOT / 'render' / ('dragonfly-%s0.npy' % k)))[..., 1] for k in 'AB']
ribs = {'far rib': (K.snap(A0, K.line(K.EDGE_A, h), reach=7), 100, 2300), 'near rib': (K.snap(B0[:2487], K.line(K.EDGE_B, 2487)), 1900, 2400)}
single = {'plane 85': look.up(st.plane(85))[..., 1], 'plane 105': look.up(st.plane(105))[..., 1]}
for name, (x, a, b) in ribs.items():
    y = np.arange(a, b)
    for off in (0, -45 if name == 'far rib' else 45):
        amp = {}
        for t, v in dict(far_layer=A, near_layer=B, **single).items():
            p = np.stack([nd.map_coordinates(v, [y, x[a:b] + off + d], order=1) for d in range(-14, 15)])
            amp[t] = float(np.median(p[12:17].mean(0) - (p[:6].mean(0) + p[-6:].mean(0)) / 2))
        print(name, 'moved %d px' % off, {k: round(v, 1) for k, v in amp.items()})
