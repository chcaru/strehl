"""One animal in the shape of another. Places that both have, under the same names in two files, pull the one onto the other by the
smoothest bend that there is (a thin plate). The test: each place is left out in turn, with
all that lie close by, and foretold by the rest."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, squares=14)
mine, theirs = kit.places(G.places, []), kit.places(G.other_places, [], 'places of the other')


def walk(p, n):
    """A place as it is, a line as n places at even steps."""
    if p.ndim == 1:
        return p.reshape(1, 2)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    u = np.linspace(0, s[-1], n)
    return np.c_[np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])]


shared = [k for k in mine if k in theirs and mine[k].ndim == theirs[k].ndim]
P, Q = kit.picture(G.master, G.turn, px=2200), kit.picture(G.other, G.turn, px=2200)
a = np.concatenate([walk(mine[k], 12) for k in shared] or [np.zeros((0, 2))]) / P.step
b = np.concatenate([walk(theirs[k], 12) for k in shared] or [np.zeros((0, 2))]) / Q.step
near = [.012 * np.ptp(p, 0).max() if len(p) else 0 for p in (a, b)]
groups = []                                                                    # places that nearly touch would crease the plate: their mean counts
for i in range(len(a)):
    for g in groups:
        if any(np.hypot(*(p[i] - p[g].mean(0))) < n for p, n in zip((a, b), near)):
            g.append(i)
            break
    else:
        groups.append([i])
a, b = (np.array([p[g].mean(0) for g in groups]).reshape(-1, 2) for p in (a, b))
if len(a) < 8:
    kit.lacks(f'it needs eight places at least that both animals have, under the same names: these two files share {len(a)}')


def bend(src, dst):
    """The thin plate that brings src to dst."""
    m, s = src.mean(0), np.sqrt(((src - src.mean(0)) ** 2).sum(1).mean())
    u = (src - m) / s
    law = lambda p: np.square(r := np.maximum(np.hypot(*(p[:, None] - u[None]).transpose(2, 0, 1)), 1e-12)) * np.log(r)
    L = np.block([[law(u), np.ones((len(u), 1)), u], [np.ones((1, len(u))), np.zeros((1, 3))], [u.T, np.zeros((2, 3))]])
    c = np.linalg.lstsq(L, np.r_[dst, np.zeros((3, 2))], rcond=1e-10)[0]

    def f(p):
        p = (np.asarray(p, np.float64) - m) / s
        return np.concatenate([np.c_[law(q), np.ones(len(q)), q] @ c for q in np.array_split(p, len(p) // 20000 + 1)])
    return f


A, B = kit.animal(P, G.outline), kit.animal(Q, None, 'the second animal')


def trunk(points, shape):
    """Where the named places lie, and a little more: beyond them the plate knows nothing."""
    hull, out = cv2.convexHull(points.astype(np.float32))[:, 0], np.zeros(shape, np.uint8)
    cv2.fillConvexPoly(out, np.round(hull).astype(np.int32), 1)
    n = int(.03 * np.ptp(points, 0).max()) * 2 + 1
    return cv2.dilate(out, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)))


here, there = trunk(a, A.shape), trunk(b, B.shape)
h, w = Q.light.shape[:2]
i, j = np.mgrid[:h // 8 + 2, :w // 8 + 2] * 8.
m = bend(b, a)(np.c_[j.ravel(), i.ravel()]).reshape(*i.shape, 2).astype(np.float32)      # from the other's place to this one's
small = np.float32([[1 / 8, 0, 0], [0, 1 / 8, 0]])
m = [cv2.warpAffine(m[..., k], small, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP) for k in (0, 1)]
worn = cv2.remap(P.light * A[..., None], *m, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT) * there[..., None]
forth = bend(a, b)
left, long = [], np.ptp(a, 0).max()
for k in range(len(a)):                                                        # with all that lie close by, or a line would foretell itself
    far = np.hypot(*(a - a[k]).T) > .05 * long
    if far.sum() > 5:
        left.append(np.hypot(*(bend(a[far], b[far])(a[k:k + 1]) - b[k:k + 1])[0]))
lo, hi = a.min(0), a.max(0)
room = .1 * (hi - lo).max()
step = ((hi - lo).max() + 2 * room) / G.squares
x, y = (np.arange(l - room, h_ + room + step / 2, step) for l, h_ in zip(lo, hi))
grid = []
for line in [np.c_[np.full(400, v), np.linspace(y[0], y[-1], 400)] for v in x] + [np.c_[np.linspace(x[0], x[-1], 400), np.full(400, v)] for v in y]:
    at = np.round(line).astype(int)
    ok = (at >= 0).all(1) & (at < here.shape[::-1]).all(1)
    ok[ok] = here[at[ok, 1], at[ok, 0]] > 0
    grid += [g for g in np.split(line, np.flatnonzero(np.diff(ok)) + 1) if len(g) > 3 and ok[np.abs(line - g[1]).sum(1).argmin()]]
H, sheet, text, at = 1500, [], [], 0
for light, mask, lines, s, t in (
        (P.light * A[..., None], A, grid, 'the one', 'on its trunk lies a square grid'),
        (worn, B * there, [forth(g) for g in grid], 'the one in the shape of the other', 'its skin moved, and the grid with it'),
        (Q.light * B[..., None], B, [], 'the other', 'as it was photographed')):
    every = np.concatenate([np.argwhere(mask[::8, ::8] > .5)[:, ::-1] * 8., *lines])
    p, q = np.maximum(every.min(0) - 8, 0).astype(int), np.minimum(every.max(0) + 8, light.shape[1::-1]).astype(int)
    v = light[p[1]:q[1], p[0]:q[0]]
    f = H / v.shape[0]
    v = kit.u8(np.clip(kit.fit(v, h=H), 0, 1))
    sheet.append(kit.lines(v, [((g - p) * f, kit.AMBER, 1) for g in lines]))
    text += [(at + 14, H + 50, s, 34, kit.INK, 'ls'), (at + 14, H + 92, t, 24, kit.DIM, 'ls')]
    at += v.shape[1] + 30
sheet = kit.strip(sheet, 30)
page = np.zeros((H + 130, sheet.shape[1], 3), np.uint8)
page[:H] = sheet
file = kit.save(G, 'one-on-the-other.jpg', kit.words(page, text))
kit.done(G, 'light from the photograph, moved by a computed bend; the grid is drawn', file, shared_places=len(a),
         a_place_left_out_is_foretold_within_percent_of_the_body=float(100 * np.median(left or [np.nan]) / kit.length(B)))
