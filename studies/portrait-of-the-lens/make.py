"""The portrait of a lens by the glints of an animal. A glint out of focus is a disc, and the disc is a picture of the lens's opening.
One glint also shows the pit that it came from; the middle of many shows what they share, and that is the lens. Two halves of the
glints are laid by themselves and compared: `halves_agree` says how much of the portrait is not chance."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, x=0, y=0, side=900, far=24, lens_at='last')
W = kit.Planes(G.planes, G.turn, G.master, least=60)
B, (i0, j0) = kit.block(W, G.side, (G.x, G.y) if G.x else None)
if G.lens_at != 'last':
    B = B[::-1]
K = len(B)
R = 40
js = np.arange(-G.far, G.far + 1)
di, dj = np.mgrid[-R:R + 1, -R:R + 1]
away = np.hypot(di, dj)
some = []
for x, y, k in kit.glints(B, 900, R + 1, 6):
    if any(np.hypot(x - s[0], y - s[1]) < 10 for s in some):
        continue
    a = B[k, y - R:y + R + 1, x - R:x + R + 1, 1].astype(np.float32)
    if a[(away > 5) & (away < 14)].max() < .45 * a[R - 1:R + 2, R - 1:R + 2].max():      # nothing as bright stands beside it
        some.append((x, y, k))
if len(some) < 40:
    kit.lacks(f'it needs lone glints, forty at least, and this place has {len(some)}')


def laid(j, which):
    """The middle of all discs at j planes from focus, each first made as bright as its neighbours."""
    got = []
    for x, y, k in which:
        if 0 <= k + j < K:
            a = B[k + j, y - R:y + R + 1, x - R:x + R + 1].astype(np.float32)
            a = a - np.percentile(a[away > R - 6], 30, axis=0)
            f = a[..., 1][away < 3 + .8 * abs(j)].mean()
            if f > 0:
                got.append(a / f)
    return np.median(got, 0) if len(got) >= 12 else None


all_ = {j: laid(j, some) for j in js}
have = [j for j in js if all_[j] is not None]
reach = int(min(-have[0], have[-1])) if have else 0
if reach < 8:
    kit.lacks(f'it needs glints that are followed 8 planes to both sides of focus, and here it is {max(reach, 0)}')
agree, lean = [], []
for j in (-reach, reach):
    p, q = (laid(j, some[o::2]) for o in (0, 1))
    if p is not None and q is not None:
        near = away < 4 + .9 * reach
        agree.append(np.corrcoef(p[..., 1][near], q[..., 1][near])[0, 1])
    a = np.clip(all_[j][..., 1], 0, None) * (away < 4 + .95 * reach)             # which side of the disc is brighter, and by how much
    lean.append(np.hypot((a * dj).sum(), (a * di).sum()) / max((a * away).sum(), 1e-6))


def disc(j, n):
    k = float(np.clip(j, -reach, reach))
    lo = int(np.floor(k))
    a = all_[lo] * (1 - (k - lo)) + all_[min(lo + 1, reach)] * (k - lo)
    a = W.seen(a.astype(np.float32))
    a = np.clip(a / max(float(np.percentile(a[..., 1][away < 3 + .8 * abs(k)], 97)), 1e-6), 0, 1.4)
    a = cv2.resize(a.astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC)
    return kit.u8(np.clip(.8 * (.7 * a + .3 * a[..., 1:2]), 0, 1))


steps = np.unique(np.round(np.array([.12, .3, .5, .75, 1]) * reach).astype(int))
n, m, gap = 420, 60, 12
w = 2 * m + len(steps) * (n + gap) - gap
page = np.zeros((2 * n + 330, w, 3), np.uint8)
text = [(m, 74, f'the lens, by {len(some)} glints of one animal', 44, kit.INK, 'ls')]
for row, (sign, words) in enumerate(((1, 'planes nearer to the lens'), (-1, 'planes behind the glint'))):
    y = 120 + row * (n + 60)
    for i, j in enumerate(steps):
        x = m + i * (n + gap)
        page[y:y + n, x:x + n] = disc(sign * j, n)
        text.append((x + n / 2, y + n + 34, f'{sign * j:+d}' + ('  ' + words if i == 0 else ''), 24, kit.DIM, 'ms'))
text.append((m, page.shape[0] - 24, 'captured light: each disc is the middle of all glints at that plane, lit to its own brightest part', 24, kit.DIM, 'ls'))
files = [kit.save(G, 'portrait.jpg', kit.words(page, text))]


def through():
    for t in range(240):
        j = reach * np.sin(2 * np.pi * t / 240)
        im = np.zeros((1080, 1080, 3), np.uint8)
        im[:1000, 40:1040] = disc(j, 1000)
        yield kit.words(im, [(40, 1050, f'{j:+.0f} planes from focus. the middle of {len(some)} glints', 26, kit.DIM, 'ls')])


files.append(kit.film(G, 'through-focus', through()))
kit.done(G, 'captured light, the middle of many glints; no lens was modelled', *files, glints=len(some), planes_each_side=reach,
         halves_agree=float(np.mean(agree)) if agree else 0., disc_grows_pixels_a_plane=kit.disc(B),
         leaning_before_and_behind=[round(float(v), 3) for v in lean])
