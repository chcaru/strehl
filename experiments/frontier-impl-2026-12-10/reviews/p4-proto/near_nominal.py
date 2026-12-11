"""Review of p4-proto, question 7(d): for a group whose members all sit within delta of their nominal places,
how far apart are the kernel (prior@0.01, R 2.5) and the nominal assembly, in units of the nominal plane's
sensor noise? Noise-free plant of the lane's scene truths (6 textured tiles of g01, real levels, the optics'
band), members displaced by delta in random directions (members 2-4), and the plant's noise model for the
unit (GAIN * level + (READ * GAIN)^2 per sample; half that for green's two-sample average).

  python near_nominal.py <lane p4-proto dir>
"""
import sys

sys.path.insert(0, sys.argv[1])
import numpy as np  # noqa: E402

from common_p4 import ea  # noqa: E402
import kernel  # noqa: E402
import placebo  # noqa: E402

pattern, pos, truths, ntex = placebo.setup()
rng = np.random.default_rng(4)
P, N = ea.P, ea.N
f = lambda v: ' / '.join('%.3f' % x for x in v)
for delta in (0.0, 0.01, 0.02, 0.03, 0.05):
    out = {'green': [], 'red': []}
    for t in range(ntex):
        for rep in range(2):
            ang = rng.uniform(0, 2 * np.pi, 3)
            d = ea.SEQ.copy()
            d[1:] += delta * np.stack([np.sin(ang), np.cos(ang)], 1)
            clean = ea.plant_members(truths[t], d, pattern, rng, noise=False)
            o, _ = ea.assemble_tile(clean, d, pattern, False, refine_d=False)
            ok, _ = kernel.assemble_tile(clean, d, pattern, 2.5, 'prior@0.01')
            for c in ('green', 'red'):
                a = np.asarray(o['a'][c], float)
                k = np.asarray(ok[c], float)
                level = a[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean()
                var = ea.GAIN * level + (ea.READ * ea.GAIN) ** 2
                var = var / 2 if c == 'green' else var
                out[c].append(ea.band_mean(ea.power(k - a)) / var)
    print('delta %.2f photosite: kernel minus nominal, difference power over one nominal plane\'s noise, median (max) over tiles: green %s (%s); red %s (%s)' % (
        delta, f(np.median(out['green'], 0)), f(np.max(out['green'], 0)), f(np.median(out['red'], 0)), f(np.max(out['red'], 0))), flush=True)
