"""What the mend does to a glint's own light at its rim.
    python -B rim.py made                      made glints with fine detail in their light, which is known
    python -B rim.py <folder today> <folder with the mend> <plane> ...     real places: the rim's light by its distance from the clip"""
import sys

from ways import *
from scipy import ndimage


def made_rims(n=40):
    """The rim: sites that both ways may write differently (inside today's window), by their true light."""
    rows = {}
    for s in range(n):
        for blur, size in ((1.1, 4), (3., 10), (6., 14)):
            P = made(seed=s, blur=blur, size=size, light=rng(s).uniform(2, 8) * 15871, texture=.35)
            v = {'today': P.today, 'mend': final(P), 'long alone': P.alone}
            raw = inner(P)[2]
            seen = P.weight() > 0
            for word, at in (('none of the four clipped', raw < PIN), ('one of the four clipped', raw >= PIN)):
                for lo, hi in ((0, 1000), (1000, 4000), (4000, 9000), (9000, 14500), (14500, 1e9)):
                    m = seen & at & (P.true >= lo) & (P.true < hi)
                    for k, a in v.items():
                        rows.setdefault((word, lo, hi, k), []).append(np.stack([a[m], P.true[m]]))
    print('made glints with fine detail: the error against the true light (rms, and its mean), DN')
    for word in ('none of the four clipped', 'one of the four clipped'):
        for lo, hi in ((0, 1000), (1000, 4000), (4000, 9000), (9000, 14500), (14500, 1e9)):
            line = ''
            for k in ('today', 'mend', 'long alone'):
                a, t = np.concatenate(rows[word, lo, hi, k], 1)
                line += '  %s %5.0f (%+5.0f)' % (k, np.sqrt(np.mean((a - t) ** 2)) if t.size else 0, np.mean(a - t) if t.size else 0)
            print('  %-25s light %5.0f to %-6.0f %6d sites%s' % (word, lo, min(hi, 999999), t.size, line))


def real(folder, mended, plane):
    P, M = Plane(folder, plane), Plane(mended, plane)
    a, b = P.full(P.today), M.full(M.today)
    at = [np.floor(P.at[0][k] + .5).astype(int) for k in (0, 1)]
    clip = P.full((P.base.raw[at[1], at[0]] >= PIN) * 1.)[..., 1] > 0
    far = ndimage.distance_transform_edt(~clip)
    print('%s, plane %d: green, its light by distance from a clipped photosite: today, mend, the long exposure alone (mean); apart, rms' % (pathlib.Path(folder).name, plane))
    c = P.full(P.alone)
    for lo, hi in ((0, .5), (.5, 1.5), (1.5, 2.5), (2.5, 3.5), (3.5, 4.5), (4.5, 6)):
        m = (far >= lo) & (far < hi)
        x, y, z = a[..., 1][m], b[..., 1][m], c[..., 1][m]
        print('  %.1f to %.1f px %5d: %7.0f %7.0f %7.0f   %5.0f' % (lo, hi, m.sum(), x.mean(), y.mean(), z.mean(), np.sqrt(np.mean((x - y) ** 2))))


if sys.argv[1] == 'made':
    made_rims()
else:
    for f, m, k in zip(sys.argv[1::3], sys.argv[2::3], sys.argv[3::3]):
        real(f, m, int(k))
