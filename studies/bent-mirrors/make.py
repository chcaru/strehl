"""How each pit is bent, read from its glint. A hollow that bends more one way than the other has two focal lines at right angles; from
the width of the glint through the planes come the gap between them and how they lie. `check` turns each glint by 90 degrees and
measures again: the lines must turn too."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, x=0, y=0, side=900, film=True)
W = kit.Planes(G.planes, G.turn, G.master, least=40)
B, (i0, j0) = kit.block(W, G.side, (G.x, G.y) if G.x else None)
K, H, V, _ = B.shape
r, R, span = kit.disc(B), 22, 14
di, dj = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
ks = np.arange(-span, span + 1)


def bent(c):
    """(gap in planes, how the first line lies, plane of the middle, how well the law fits) of one glint, [plane, i, j]."""
    c = c - np.minimum(np.percentile(c, 20, axis=(1, 2)), np.percentile(c[span], 60))[:, None, None]
    near = np.hypot(di, dj) < (np.abs(ks) * r + 6)[:, None, None]
    c = np.where(near & (c > .18 * c.max((1, 2), keepdims=True)), c, 0)
    n = c.sum((1, 2)) + 1e-6
    x, y = (c * dj).sum((1, 2)) / n, (c * di).sum((1, 2)) / n
    X, Y = dj[None] - x[:, None, None], di[None] - y[:, None, None]
    xx, yy, xy = ((c * q).sum((1, 2)) / n for q in (X * X, Y * Y, X * Y))
    round_, a = np.polyfit(ks, xx + yy, 2), np.stack([xx - yy, 2 * xy])
    if round_[0] <= 1e-4:
        return None
    line = np.polyfit(ks, a.T, 1)
    left = 1 - ((a.T - ks[:, None] * line[0] - line[1]) ** 2).sum() / max(((a.T - a.T.mean(0)) ** 2).sum(), 1e-9)
    gap = np.hypot(*line[0]) / round_[0]
    return gap, .5 * np.arctan2(line[0][1], line[0][0]), -round_[1] / 2 / round_[0], left


found, turned = [], []
for x, y, k in kit.glints(B, 900, R + 1, span):
    if any(np.hypot(x - f[0], y - f[1]) < 16 for f in found):
        continue
    c = B[k - span:k + span + 1, y - R:y + R + 1, x - R:x + R + 1, 1].astype(np.float32)
    edge = np.hypot(di, dj) > R - 5
    if c[span][edge].mean() > .3 * c[span, R - 1:R + 2, R - 1:R + 2].mean():       # it does not stand alone
        continue
    b, t = bent(c), bent(np.rot90(c, axes=(1, 2)))
    if b and t and b[3] > .5 and abs(b[2]) < 7 and b[0] < 16:
        found.append((x, y, k, *b))
        turned.append(np.degrees(abs((t[1] - b[1] + np.pi) % np.pi - np.pi / 2)))
if len(found) < 12:
    kit.lacks(f'it needs lone glints that can be followed through focus: this place has {len(found)}, and a dozen is the least')
order = sorted(found, key=lambda f: -f[3] * f[6])
pick = []
for f in order:
    if all(np.hypot(f[0] - p[0], f[1] - p[1]) > 60 for p in pick):
        pick.append(f)
rows = pick[:6]
tone = kit.exposure(W.whole[i0:i0 + H, j0:j0 + V], 97.5, 1.8)
photo = kit.u8(kit.toned(np.maximum(W.whole[i0:i0 + H, j0:j0 + V], 0), tone))
w, m = 2200, 24
s = (w - 2 * m) / V
a = int(np.clip(np.mean([f[1] for f in rows]) - .3 * H, 0, .4 * H))
top = cv2.resize(photo[a:a + int(.62 * H)], None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
js = (-14, -9, -6, -4, -2, -1, 0, 1, 2, 4, 6, 9, 14)
rows = [f for f in pick if 20 < f[1] - a < .62 * H - 20][:6]
n = (w - 2 * m - 80) // len(js) - 6
page = np.zeros((top.shape[0] + 2 * m + 70 + len(rows) * (n + 6) + 120, w, 3), np.uint8)
page[m:m + top.shape[0], m:m + top.shape[1]] = top
hair = []
for f in found:
    x, y = m + (f[0] + .5) * s, m + (f[1] - a + .5) * s
    if not m + 20 < y < m + top.shape[0] - 20:
        continue
    for turn, c, l in ((0, kit.AMBER, 12 + 5 * f[3]), (np.pi / 2, (120, 186, 255), .6 * (12 + 5 * f[3]))):
        d = np.array([np.cos(f[4] + turn), np.sin(f[4] + turn)])
        hair += [([(x, y) + q * .35 * l * d, (x, y) + q * l * d], c, 2) for q in (1, -1)]
page = kit.lines(page, hair)


def glint(f, j, n):
    k = np.clip(f[2] + f[5] + j, 0, K - 1.001)
    p = [B[int(k) + q, f[1] - R:f[1] + R + 1, f[0] - R:f[0] + R + 1].astype(np.float32) for q in (0, 1)]
    v = W.seen(p[0] * (1 - k % 1) + p[1] * (k % 1))
    v = cv2.resize(v, (n, n), interpolation=cv2.INTER_CUBIC)
    return kit.u8(np.clip(v / max(float(np.percentile(v.max(-1), 99.5)), 1e-6) * .92, 0, 1))


y = m + top.shape[0] + 64
text = [(m + 80 + q * (n + 6) + n / 2, y - 14, f'{j:+d}' if j else '0', 22, kit.DIM, 'ms') for q, j in enumerate(js)]
for i, f in enumerate(rows):
    for q, j in enumerate(js):
        page[y:y + n, m + 80 + q * (n + 6):m + 80 + q * (n + 6) + n] = glint(f, j, n)
    text += [(m + 20, y + n / 2 + 10, str(i + 1), 34, kit.INK, 'ls'), (m + f[0] * s + 24, m + (f[1] - a) * s - 24, str(i + 1), 34, kit.INK, 'ls')]
    y += n + 6
text += [(m, y + 44, "each row: one pit's glint through its planes, counted from the middle of its two focal lines. amber: how the first line lies. blue: the second", 25, kit.DIM, 'ls'),
         (m, y + 82, 'the longer, the more the two bends differ. captured light, each frame lit to its own brightest point; the hairlines are measured and drawn', 25, kit.DIM, 'ls')]
files = [kit.save(G, 'bent-mirrors.jpg', kit.words(page, text))]
if G.film:
    nine = (pick * 9)[:9]

    def through():
        way = np.r_[np.full(8, -14.), -14 * np.cos(np.linspace(0, np.pi, 130)), np.full(8, 14.), 14 * np.cos(np.linspace(0, np.pi, 130))]
        for j in way:
            im = np.zeros((1130, 1080, 3), np.uint8)
            for i, f in enumerate(nine):
                p, q = (i // 3) * 362, (i % 3) * 362
                im[p:p + 356, q:q + 356] = glint(f, j, 356)
            bar = [([(120 + 30 * (v + 14), 1100), (120 + 30 * (v + 14), 1100 - (14 if v % 7 == 0 else 7))], kit.HAIR, 1) for v in range(-14, 15)]
            yield kit.lines(im, bar + [([(120, 1100), (960, 1100)], kit.HAIR, 1), ([(120 + 30 * (j + 14), 1078), (120 + 30 * (j + 14), 1106)], kit.AMBER, 3)])
    files.append(kit.film(G, 'through-focus', through()))
gaps = np.array([f[3] for f in found])
way = np.exp(2j * np.array([f[4] for f in found]))
kit.done(G, 'captured light; the hairlines are drawn from a measurement', *files, glints=len(found), gap_in_planes_middle=float(np.median(gaps)),
         gap_in_planes_tenth_largest=float(np.percentile(gaps, 90)), check_turned_90_off_by_degrees=float(np.median(turned)),
         all_lie_alike=float(abs(way.mean())))
