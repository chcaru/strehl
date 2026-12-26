"""What the two halves of noise.py differ by: a level, or noise. From noise.npz of each subject.
    python -B noise2.py
Per kind of site: the middle of (A - B) over the light, and the figure of noise.py once more on the difference less its own mean over 9 x 9 sites (scaled for what that takes off white noise). Must fail: B with 3 times the kept noise added by hand."""
from scipy import ndimage as nd

from fin import *

rng = np.random.default_rng(5)
for name in SUBJECTS:
    z = np.load(OUT / name / 'noise.npz')
    e = np.zeros(z['ref'].shape, bool)
    e[60:-60, 60:-60] = True
    P = z['P']
    for a in ('today', 'rule', 'rule, no layer', 'made'):
        b = 'today' if a == 'made' else a
        A, B_, w = z[b + ' even'], z[b + ' odd'], z[b + ' whole']
        if a == 'made':
            B_ = B_ + rng.normal(0, 3, P.shape) * np.sqrt(P)
        d = A - B_
        h = (d - nd.uniform_filter(d, 9)) / np.sqrt(1 - 1 / 81)
        print('%-10s %-15s' % (name, a), ' | '.join('%s: level %+.3f of the light, left %.2f' % (k, np.median((d / np.maximum(w, 1))[z[m] & e]), np.median((h * h / (2 * P))[z[m] & e]) / .455) for k, m in (('core', 'core'), ('filled', 'fill'), ('edge', 'edge'), ('plain', 'plain'))), flush=True)
