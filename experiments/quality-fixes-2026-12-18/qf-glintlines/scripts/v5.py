"""The haze under the wider ring: may the ring add light that is low over the body, or that is smooth? With v1's cores refused. Judged on the ring arm alone."""
import v3, v4
from v3 import *
def draw5(l, A, g, keepf):
    c0 = A.core, A.mask, A.k; A.core = (A.core*(1-g)).astype(F); A.mask = np.where(l.den > 0, box(big(A.core, A.R), A.R//2), 0); A.k = big(A.core, 1); q = A.draw(g)
    if A.ring == 'layer' and keepf is not None: keep = np.maximum(keepf(l, A), np.clip(A.k, 0, 1)); q = np.where(q > l.m, l.m+keep*(q-l.m), q)
    A.core, A.mask, A.k = c0; return q
ramp = lambda x, a, b: np.clip((x-a)/(b-a), 0, 1)
F_ = {'none': None}
for a, b in ((1.2, 1.8), (1.5, 2.5), (1.8, 3)): F_[f'over the body {a}..{b}'] = lambda l, A, a=a, b=b: ramp(np.maximum(l.g, 0)/l.b, a, b)
for r in (3, 5): F_[f'near a bright thing of the layer, {r} sites, 2..4'] = lambda l, A, r=r: box(big(ramp(np.maximum(l.g, 0)/l.b, 2, 4), r), 1)
F_['near one, 2 sites, 4..8'] = lambda l, A: box(big(ramp(np.maximum(l.g, 0)/l.b, 4, 8), 2), 1)
F_['near one, 4 sites, 4..8'] = lambda l, A: box(big(ramp(np.maximum(l.g, 0)/l.b, 4, 8), 4), 1)
for t, f in F_.items(): v3.draw = lambda l, A, g, r: draw5(l, A, g, f); judge(t, lambda l: l.v1, True)
