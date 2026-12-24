"""Is the last clamp's floor the flat fill?    python -B floor.py <tag>    on the card, under render.py cmd
At each place, against the capture's own grain (kept/alike, as the referee): today's fold; the least value of all planes at every px, by itself; the sum before the clamp, its grain
taken over TODAY's local light, since its own passes zero; the clamp held to the planes within 4 of the coarse scales' depth. And how much of today's picture is that least value."""
import json
import sys

import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter

import fold
import stage

S = fold.opened(sys.argv[1])
j = json.load(open('G:/strehl-work/qf-pitfloor/stage/%s-depth.json' % sys.argv[1]))
N = {'hold': ('depth', 0, 4)}
L = N | dict(floorheld=1)
RCF, F5 = stage.RCF, stage.F5
A = {'today': {}, 'sum before the clamp': dict(clamp=0), 'clamp held near': N, 'rule cf': RCF, 'rule cf, held': RCF | N, 'rule cf + F5': RCF | dict(floor=F5), 'rule cf + F5, held': RCF | dict(floor=F5) | N,
     'rule cf + F5, sum': RCF | dict(floor=F5, clamp=0), 'least held': L, 'least held 8': L | dict(hold=('depth', 0, 8)), 'least held, 24 off': L | dict(hold=('depth', 24, 4)),
     'lead, least held': L | dict(hold=('lead', 0, 4)), 'lead, planes after it': L | dict(hold=('lead', 2, 2)), 'cf, lead, after': RCF | L | dict(hold=('lead', 2, 2)),
     'cf, least held': RCF | L, 'cf + F5, least held': RCF | dict(floor=F5) | L}
g = {n: fold.picture(v, 1) for n, v in fold.fold(S, A, stage.depth(S) | {'lead': stage.lead(S)})[0].items()}
lo = None
for i in range(S.n):
    v = S.raw(i)[:12]
    lo = v if lo is None else np.minimum(lo, v)
g['least of all planes'] = fold.picture(lo, 1)
H = 36
print('%-6s px at the least value; kept/alike: ' % sys.argv[1] + ', '.join(g))
for q, (y, x) in j['here'].items():
    c = np.s_[y - H:y + H, x - H:x + H]
    a, b = (fold.picture(S.raw(j['best'][q] + i)[:12], 1)[c].astype(np.float64) for i in (0, 1))
    m = np.zeros((2 * H, 2 * H), bool)
    m[12:-12, 12:-12] = True
    l = gaussian_filter(a, 3)
    m &= ~binary_dilation(l > 2 * np.median(l[m]), iterations=4)
    t = np.maximum(gaussian_filter(g['today'][c].astype(np.float64), 3), 1)
    bd = lambda v, l: (gaussian_filter(v, .8) - gaussian_filter(v, 3)) / l      # noqa: E731
    cov = lambda u, v: float(np.cov(u[m], v[m])[0, 1])      # noqa: E731
    wa, wb = bd(a, np.maximum(gaussian_filter(a, 3), 1e-6)), bd(b, np.maximum(gaussian_filter(b, 3), 1e-6))
    k = cov(wa, wb)
    o = []
    for n, u in g.items():
        u = u[c].astype(np.float64)
        w = bd(u, t if 'sum' in n else np.maximum(gaussian_filter(u, 3), 1))
        o.append('%5.2f/%4.2f' % (cov(w, wa) / k, cov(w, wa) / np.sqrt(max(cov(w, w), 1e-30) * k)))
    print('  %s %.2f ' % (q, (g['today'][c] <= g['least of all planes'][c])[m].mean()), '  '.join(o))
