"""Named crumbs, fibres and scratches covered with skin from beside them. It finds nothing by itself: the places are named.

    got = dust_list(light, crumbs=[(x, y, radius)], strokes=[([(x, y), (x2, y2)], width)])
    got['light'], got['laid']

From clean.py of the green scarab, with its typed places left behind. For each place the ring round it is held against rings nearby, the one
that is most like it gives its skin, and what still differs at the rim is spread over the inside, so that no edge is laid. On a
photograph with a kept history the bench's cover(S, places) does the same as a layer that can be taken back; crumbs(S) finds places.
"""
import cv2
import numpy as np


def _soft(a, r):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(r), borderType=cv2.BORDER_REFLECT)


def _disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)


def _moved(a, dy, dx):
    m = np.float32([[1, 0, -dx], [0, 1, -dy]])
    return cv2.warpAffine(a, m, a.shape[1::-1], flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def _covered(light, hole, never):
    """The hole filled from beside it. `never`: what no skin may be taken from."""
    ys, xs = np.nonzero(hole)
    reach = max(np.ptp(ys), np.ptp(xs)) + 1
    thick = 2 * float(cv2.distanceTransform(hole, cv2.DIST_L2, 5).max())
    pad = int(3 * thick + 24)
    box = np.s_[max(ys.min() - pad, 0):ys.max() + pad + 1, max(xs.min() - pad, 0):xs.max() + pad + 1]
    part, h, bad = light[box], hole[box], never[box]
    ring = (cv2.dilate(h, _disc(5)) > 0) & (h == 0)
    use = ring & (bad == 0)
    if use.sum() < 12:
        return None
    best = None
    look = np.log2(np.maximum(np.stack([_soft(part[..., c], 1) for c in range(3)], -1), 0) + 1e-3)
    for far in (thick + 6, 1.5 * thick + 9, 2.2 * thick + 12):
        for turn in np.arange(16) * np.pi / 8:
            dy, dx = int(round(far * np.sin(turn))), int(round(far * np.cos(turn)))
            if max(abs(dy), abs(dx)) >= min(pad, *h.shape):
                continue
            fair = _moved((bad == 0).astype(np.uint8), dy, dx)
            if fair[h > 0].mean() < 1 or fair[use].mean() < .8:
                continue
            off = float(np.abs(look - _moved(look, dy, dx))[use].mean())
            if best is None or off < best[0]:
                best = off, dy, dx
    if best is None:
        return None
    skin = _moved(part, *best[1:])
    lack, left = np.zeros_like(part), np.ones(h.shape, np.float32)                  # what differs at the ring, led over the hole
    for r in (2.5, 5, 10, max(reach / 2, 12)):
        have = _soft(use, r)
        share = left * np.clip(have / .1, 0, 1)
        lack += share[..., None] * np.stack([_soft((part - skin)[..., c] * use, r) for c in range(3)], -1) / np.maximum(have, 1e-4)[..., None]
        left = left - share
    soft = np.clip(1.6 * _soft(cv2.dilate(h, _disc(1)), 1.2), 0, 1)
    soft = np.where(h > 0, 1, soft * (cv2.dilate(h, _disc(3)) > 0))[..., None]
    out = light.copy()
    out[box] = part + (np.maximum(skin + lack, 0) - part) * soft
    return out


def dust_list(light, crumbs=(), strokes=()):
    """`crumbs`: (x, y, radius) each, a little larger than what is seen. `strokes`: ([points along it], width) each, for a fibre or a
    scratch. All in pixels of this picture."""
    light = np.asarray(light, np.float32)
    holes = []
    for x, y, r in crumbs:
        holes.append(cv2.circle(np.zeros(light.shape[:2], np.uint8), (int(round(x)), int(round(y))), max(int(round(r)), 1), 1, -1))
    for points, wide in strokes:
        line = np.int32(np.round(points)).reshape(-1, 1, 2)
        holes.append(cv2.polylines(np.zeros(light.shape[:2], np.uint8), [line], False, 1, max(int(round(wide)), 1)))
    holes = [h for h in holes if h.any()]
    if not holes:
        return {'light': light.copy(), 'nothing': 'no place was named: crumbs=[(x, y, radius)] or strokes=[([(x, y), (x2, y2)], width)]'}
    never, out, done = cv2.dilate(np.max(holes, 0), _disc(2)), light.copy(), 0
    for h in holes:
        got = _covered(out, h, never)
        out, done = (out, done) if got is None else (got, done + 1)
    laid = (out != light).any(-1).astype(np.float32)
    return {'light': out, 'laid': laid, 'covered': done, 'with no skin beside them': len(holes) - done}


SIZE = 300


def _skin(seed=2):
    rng = np.random.default_rng(seed)
    grain = np.exp(cv2.GaussianBlur(rng.normal(size=(SIZE, SIZE)), (0, 0), 1.2) * .5).astype(np.float32)
    slope = np.linspace(.7, 1.4, SIZE, dtype=np.float32)
    return np.float32([.02, .024, .012]) * (grain * slope)[..., None]


def small():
    """A crumb and a scratch, twice as light as the skin, lose more than eight tenths of what they stand out; the rest stays."""
    for seed in (2, 3, 4):
        whole = _skin(seed)
        crumb, scratch = np.zeros((2, SIZE, SIZE), np.uint8)
        cv2.circle(crumb, (SIZE // 3, SIZE // 3), 9, 1, -1)
        a, b = (SIZE // 2, SIZE // 2), (SIZE // 2 + 90, SIZE // 2 + 60)
        cv2.line(scratch, a, b, 1, 3)
        light = whole * (1 + crumb + scratch)[..., None].astype(np.float32)
        got = dust_list(light, crumbs=[(SIZE // 3, SIZE // 3, 11)], strokes=[([a, b], 6)])
        assert got['covered'] == 2
        for at in (crumb > 0, scratch > 0):
            before, after = (abs(v[at].mean() / whole[at].mean() - 1) for v in (light, got['light']))
            assert after < .2 * before, (seed, before, after)
        named = cv2.line(cv2.circle(np.zeros((SIZE, SIZE), np.uint8), (SIZE // 3, SIZE // 3), 11, 1, -1), a, b, 1, 6)
        far = cv2.dilate(named, _disc(6)) == 0
        assert (got['light'][far] == light[far]).all()
    assert (dust_list(light)['light'] == light).all()


def harm():
    """A hair that ends in a named crumb is cut or led on there: nothing beside it knows where its tip was."""
    light, m = _skin(), SIZE // 2
    light[m - 1:m + 1, :m + 4] = .2
    got = dust_list(light, crumbs=[(m, m, 10)])['light'][m - 1:m + 1].mean((0, 2))
    assert got[m + 1:m + 4].mean() < .6 * .2 or got[m + 5:m + 9].mean() > .4 * .2
