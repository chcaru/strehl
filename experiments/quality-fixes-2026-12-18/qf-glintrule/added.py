"""The three places that the glint guard's review added, by table.py's line measure: the arm's fine structure along the sharp shot's, and along the picture of today without the layer, within 6 px; in green, and in blue for the blue line.
    python -B added.py"""
from scipy import ndimage as nd

from fin import *

for name, x, y, k in (('beetle', 4925, 3714, 2), ('beetle', 4671, 3003, 1), ('beetle', 4671, 3003, 2), ('dragonfly', 3332, 4087, 1)):
    X, Y = corner(name)
    z = np.load(OUT / name / 'cuts' / ('%d-%d.npz' % (x, y)))
    hp = lambda c: (lambda q: q - nd.gaussian_filter(q, 1.5))(c[..., k].astype(float))[24:37, 24:37]
    cut = lambda a: hp(up(arm(name, a))[y - Y - 30:y - Y + 31, x - X - 30:x - X + 31])
    s, o = hp(z['cut'][45:106, 45:106]), cut(REF)
    print('%s %d,%d %s, plane %d, %d px from a side:' % (name, x, y, 'RGB'[k], z['plane'], cut_edge(name, x, y)), ' | '.join('%s %.2f %.2f' % (a, (cut(a) * s).sum() / (s * s).sum(), (cut(a) * o).sum() / (o * o).sum()) for a in ARMS[name]))
