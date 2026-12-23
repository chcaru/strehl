"""Which reading tells a hot site from light that rests?   python tell.py SCAN.npz CUT.npz DARK.npz [OUT.json]

For every site that stands out in five or more of the eight groups, over those groups:
  level     the mean of its eight same-colour neighbours, DN
  E         its excess over them, mean of the four shots
  other     the excess of the OTHER photosites that saw the same four places in the group's other shots, over the same ring, brought to the
            site's colour by the ratio of the two levels, as a share of E: 1 for light, 0 for a hot site
  adjacent  the same without the order of the shots: the four photosites one px beside it, in the same frames, as a share of E
  isolated  the ring's spread over E (the engine's test for a still picture)
Truth: `hot` when the excess in the dark set's groups is over 5 sigma of a group's mean in the median group of its longest or shortest time."""
import json
import sys

import numpy as np

SEQ = [(0, 0), (1, 0), (1, -1), (0, -1)]
RB = [(-2, -2), (-2, 0), (-2, 2), (0, -2), (0, 2), (2, -2), (2, 0), (2, 2)]
GR = [(-1, -1), (-1, 1), (1, -1), (1, 1), (-2, 0), (2, 0), (0, -2), (0, 2)]
G, R0 = .404, 1.334
sg = lambda v: np.sqrt(G * np.maximum(v, 0) + R0 ** 2)      # noqa: E731


def scene_other(p, green):
    """p: groups, 4 shots, 9, 9 about one site. The green seen at each place, from the shots in which that place falls on a green photosite, the
    site itself left out. Site places (y, x), 0 at the site, -3..3."""
    s = np.full((len(p), 7, 7), np.nan, np.float32)
    odd = 0 if green else 1                      # parity of (y + x) of a green photosite relative to the site
    for y in range(-3, 4):
        for x in range(-3, 4):
            v = []
            for k, (sy, sx) in enumerate(SEQ):
                a, b = y - sy, x - sx            # the photosite that sees the place (y, x) in shot k
                if (a + b) % 2 == odd and (a, b) != (0, 0) and abs(a) <= 4 and abs(b) <= 4:
                    v.append(p[:, k, 4 + a, 4 + b])
            s[:, y + 3, x + 3] = np.mean(v, 0) if v else np.nan
    return s


def read(p, green):
    """Per group: level, E, other's level, other's E, adjacent's E over its own level, largest sample near, spread."""
    p = p.astype(np.float32)
    ring = GR if green else RB
    own = p[:, :, 4, 4].mean(1)
    r = np.stack([p[:, :, 4 + y, 4 + x].mean(1) for y, x in ring], 1)
    s = scene_other(p, green)
    block = lambda y, x: np.mean([s[:, 3 + y + a, 3 + x + b] for a, b in SEQ if abs(y + a) <= 3 and abs(x + b) <= 3], 0)      # noqa: E731
    o, ro = block(0, 0), np.stack([block(y, x) for y, x in ring], 1)
    adj = np.stack([p[:, :, 4 + y, 4 + x].mean(1) for y, x in ((0, 1), (0, -1), (1, 0), (-1, 0))], 1).mean(1)
    far = np.stack([p[:, :, 4 + y, 4 + x].mean(1) for y, x in ((0, 3), (0, -3), (3, 0), (-3, 0), (2, 1), (2, -1), (-2, 1), (-2, -1), (1, 2), (1, -2), (-1, 2), (-1, -2))], 1).mean(1)
    rs = np.sort(r, 1)
    return np.stack([r.mean(1), own - r.mean(1), ro.mean(1), o - ro.mean(1), far, adj - far, p[:, :, 1:8, 1:8].max((1, 2, 3)), rs[:, 6] - rs[:, 1]], 1)


def table(scan, cut, dark, least=5):
    z, c, d = np.load(scan), np.load(cut), np.load(dark)
    rows, groups = z['rows'], list(z['groups'])
    P, x, y, n = c['p'], c['x'], c['y'], c['n']
    where = {}
    for r in rows:
        where.setdefault((int(r[1]), int(r[2])), []).append(int(r[0]))
    q = d['p'].astype(np.float32)
    out = []
    t = d['shutter']
    for i in range(len(x)):
        if n[i] < least:
            continue
        green = (x[i] + y[i]) % 2 == 1
        g = where[(int(x[i]), int(y[i]))]
        v = read(P[g][:, :, i], green)
        ring = GR if green else RB
        e = q[:, :, i, 4, 4].mean(1) - np.median([q[:, :, i, 4 + a, 4 + b].mean(1) for a, b in ring], 0)
        s = float(sg(0)) * np.sqrt(1 + 1 / 8) / 2
        hot = any(np.median(e[np.isclose(t, u, rtol=.1)]) > 5 * s for u in (t.min(), t.max()))
        ratio = np.maximum(v[:, 0], .5) / np.maximum(v[:, 2], .5)
        out.append(dict(i=i, x=int(x[i]), y=int(y[i]), green=bool(green), n=int(n[i]), hot=bool(hot), dark=float(np.median(e[np.isclose(t, t.min(), rtol=.1)])),
                        level=float(np.median(v[:, 0])), E=float(np.median(v[:, 1])), other=float(np.median(v[:, 3] * ratio / v[:, 1])),
                        other_abs=float(np.median(v[:, 3] / v[:, 1])), adjacent=float(np.median(v[:, 5] * v[:, 0].clip(.5) / v[:, 4].clip(.5) / v[:, 1])),
                        isolated=float(np.median(v[:, 7] / v[:, 1])), top=float(np.median(v[:, 6])), groups=[groups.index(k) for k in g]))
    return out


if __name__ == '__main__':
    o = table(*sys.argv[1:4])
    if len(sys.argv) > 4:
        json.dump(o, open(sys.argv[4], 'w'), indent=0)
    h = np.array([r['hot'] for r in o])
    print('sites', len(o), 'hot', h.sum(), 'not', (~h).sum())
    for k in ('level', 'E', 'other', 'other_abs', 'adjacent', 'isolated', 'top'):
        v = np.array([r[k] for r in o])
        f = lambda w: np.percentile(w, [0, 1, 10, 50, 90, 99, 100]).round(3).tolist() if len(w) else []      # noqa: E731
        print('%-10s hot %s\n           not %s' % (k, f(v[h]), f(v[~h])))
    print('not hot, or hot and like light:')
    for r in o:
        if not r['hot'] or r['other'] > .3:
            print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
