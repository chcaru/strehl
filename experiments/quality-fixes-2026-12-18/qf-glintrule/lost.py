"""Places where an arm loses fine structure: a copy of the glint reviewer's harm search (reviews/qf-glintlines/scripts/harms2.py), for this lane's arms.
    python -B lost.py [subject ...]
A spot: 60 px or more with under 0.4 of the fine structure that both a reference picture and the sharpest shots have, 300 px inside the cut edges, where the arm's green differs from the reference. References: today without the layer (his), and the rule without the layer for the arms of the rule.
Control: today and today with the guard must give his counts, dragonfly 3 and 0, scarab 12 and 10, beetle 0 and 0."""
from scipy import ndimage as nd

from fin import *

rt = lambda v: np.sqrt(np.clip(v[..., 1], 0, None) + 2e-4)
hp = lambda r: nd.gaussian_filter(r, .7) - nd.gaussian_filter(r, 2.)
pool = lambda q: np.sqrt(nd.uniform_filter(q * q, 9))
E = 300
for name in sys.argv[1:] or SUBJECTS:
    f = OUT / name / 'most.npy'
    if not f.exists():
        h = head(name)
        W, H = 2 * h['rect'][2], 2 * h['rect'][3]
        most = np.zeros((H, W), 'f4')
        for q, v in planes(name):
            r = np.empty((H, W), 'f4')
            for p, (dx, dy, c) in zip(v, h['sites']):
                if c == 1:
                    r[dy::2, dx::2] = p
            most = np.maximum(most, pool(hp(np.sqrt(np.maximum(r, 0) / 14848 + 2e-4))))
        np.save(f, up(most))
    most = np.load(f)
    X, Y = corner(name)
    V = {a: rt(up(arm(name, a))) for a in ARMS[name]}
    e = np.zeros(most.shape, bool)
    e[E:-E, E:-E] = True
    for base, arms in ((REF, ('today', 'today, guard', 'rule', 'rule, guard', 'rule, no layer')), ('rule, no layer', ('rule', 'rule, guard'))):
        q0 = pool(hp(V[base]))
        floor, ref = np.percentile(q0[e], 50), np.minimum(q0, most * 1.2)
        for a in arms:
            q = pool(hp(V[a]))
            bad = e & (nd.uniform_filter(np.abs(V[a] - V[base]), 9) > 1e-4) & (q < .4 * ref) & (ref > 1.5 * floor)
            lab, n = nd.label(nd.binary_closing(bad, iterations=3))
            size = np.bincount(lab.ravel(), minlength=n + 1)[1:]
            big = np.flatnonzero(size >= 60) + 1
            b = sorted(((float((ref - q)[lab == k].sum()), *map(int, nd.center_of_mass(lab == k)[::-1]), int(size[k - 1])) for k in big), reverse=True)
            print('%s, %s, held against %s: %d spots, %d px %s' % (name, a, base, len(b), bad.sum(), ['%d,%d (%d)' % (X + x, Y + y, z) for _, x, y, z in b[:14]]), flush=True)
