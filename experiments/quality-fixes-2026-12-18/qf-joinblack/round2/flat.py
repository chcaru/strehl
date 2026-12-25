"""What holding planes at one exposure's noise costs where bright light has no detail: a made flat glint, every plane from the shorter exposure, or a share of them.
    python -B flat.py        noise of the merge in green, as a share of one plane's, by `times`; today's rule first"""
from even import *
from mine import guard

guard(6)
N, SIDE = 182, 128
K, STEP_VAR = 80.0, 0.0


class Made(Kept):
    def __init__(self, light, share, bump=0.0):
        super().__init__('mend')
        self.w = self.h = SIDE
        self.about = {**self.about, 'rect': [0, 0, SIDE, SIDE]}
        self.light, self.share, self.bump = light, share, bump
        self.over = 1                                                              # every site of it may be short: the plane's own noise is told, not found

    def _read(self, q):
        r = np.random.default_rng([3, q])
        L = np.full((SIDE, SIDE), self.light, 'f4')
        a, b = 1.7796, .404                                                        # one photosite's noise: var = a + b light
        short = (q * 37 % N) < self.share * N
        v = K * K * (a + b * L / K) if short else a + b * L
        p = L + np.sqrt(v) * r.standard_normal((12, SIDE, SIDE), 'f4')
        return np.concatenate([p, (v / 2)[None]]).astype('f4')


for light_, share in ((20000, 1), (60000, 1), (150000, 1), (16000, .5), (16000, .1)):
    row = []
    for t in (None, 0, 1, 2, 3, 4, 6, 10):
        w = Made(light_, share)
        m = R.Merge(w, RECIPE) if t is None else Even(w, t)
        out = light(m)[:, 16:-16, 16:-16]
        one = np.sqrt((K * K * (1.7796 + .404 * light_ / K)))
        row.append('%s %.3f (%+.0f)' % ('today' if t is None else t, out[1:3].std() / one, out[1:3].mean() - light_))
    print('light %6d, %3d %% of the planes from the shorter one, its noise %.0f DN |' % (light_, 100 * share, one), ', '.join(row), flush=True)
print('peak %.2f' % guard.peak)
