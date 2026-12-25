"""Level::add copied in numpy: one power of two for a place, against 64 bits, over orders and spans; then the author's two folds."""
import numpy as np, json, pathlib
rng = np.random.default_rng(3); P = 20000; f = np.float32
def run(w, d):
    top = np.full(P, -10**6); num = np.zeros(P, f); den = np.zeros(P, f); n64 = np.zeros(P); d64 = np.zeros(P)
    for v, x in zip(w, d):
        e = np.where(v > 0, np.frexp(v)[1] - 1, -10**6); up = e > top; s = np.where(up, np.ldexp(1., np.clip(top - e, -1000, 0)), 1.); nt = np.maximum(top, e)
        num = (num.astype(float) * s).astype(f); den = (den.astype(float) * s).astype(f); top = nt; z = np.where(v > 0, np.ldexp(v, np.clip(-top, -10**5, 10**5)), 0).astype(f)
        num = num + z * x.astype(f); den = den + z; n64 += v * x; d64 += v
    return num / den, n64 / d64
for name, span in (('weights within 2^10', 10), ('within 2^40', 40), ('within 2^300', 300), ('within 2^900', 900)):
    for order in ('mixed', 'rising', 'falling'):
        w = np.ldexp(1., -rng.uniform(0, span, (182, P)).astype(int)) * rng.uniform(1, 2, (182, P)); d = rng.normal(0, 1, (182, P)) * 30000
        if order != 'mixed': w = np.sort(w, 0)[::1 if order == 'rising' else -1]
        a, b = run(w, d); print('%-22s %-8s bands of 30,000 DN: farthest %.4f DN, 99.9 %% %.4f' % (name, order, np.abs(a - b).max(), np.quantile(np.abs(a - b), .999)))
w = np.array([1e-9] * 100 + [1.] + [1e-9] * 100)[:, None] * np.ones((1, P)); d = np.array([5000.] * 100 + [0.] + [5000.] * 100)[:, None] * np.ones((1, P)); a, b = run(w, d); print('200 planes of 1e-9 at 5000 DN round one of weight 1 at 0 DN: 32 bits %.6f, 64 bits %.6f' % (a[0], b[0]))
F = pathlib.Path('G:/strehl-work/qf-pitfit/folds')
from cmp1 import up
for s in ('beetle', 'scarab', 'dragonfly'):
    a, b = up(F / f'p1-{s}-pits')[0], up(F / f'p1-{s}-pits64')[0]; d = np.abs(a - b); i = np.unravel_index(d.argmax(), d.shape); print(s, '32 against 64 bits: 99.9 %% %.4f farthest %.3f at a light of %.0f DN; equal to the bit %.3f; over 0.1 DN %d' % (np.quantile(d, .999), d.max(), b[i], (d == 0).mean(), (d > .1).sum()))
