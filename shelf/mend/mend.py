"""A patch with the wrong colour or no drawing, laid to the light and colour of the skin round it. Its own fine detail stays:
only the smooth light under it is exchanged, and the exchange fades out over a soft rim, so no hard edge is laid.

    got = mend(light)                              # looks for flat patches of another hue by itself
    got = mend(light, spots=[(x, y, radius)])      # or takes the places that were named, in pixels here
    got['light'], got['laid'], got['patches']

From the mend.py of the black jewel beetle, without its shield, its typed places and its numbers of light. Where the shots of the
place are at hand, a true mend is a merge of the planes that are sharp there: fold(w, inside=(x, y, r)). This one invents skin.
"""
import cv2
import numpy as np


def _soft(a, r):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(r), borderType=cv2.BORDER_REFLECT)


def _disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)


def _usual(a, r=48):
    """The middle value of a wide neighbourhood, so that a mirror beside dark skin does not colour what counts as usual there."""
    small = cv2.resize(np.clip(a, 0, 1), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    mid = cv2.medianBlur((small * 255 + .5).astype(np.uint8), min(2 * (r // 4) + 1, 2 * (min(small.shape) // 2) - 1))
    return cv2.resize(mid.astype(np.float32) / 255, a.shape[::-1], interpolation=cv2.INTER_LINEAR)


def _found(light, stops, flat, hue, least, largest, apart):
    """Patches in skin whose grain is under `flat` of what is usual, and whose colour stands off the colour round them. A merge leaves small
    ones of about the light of the skin: what is large, or much brighter or darker, is a mirror, an eye or a pit, and stays."""
    fine = _soft(np.abs(stops - _soft(stops, 2.5)), 4)
    lit = stops > np.percentile(stops, 10)
    usual = np.median(fine[lit]) if lit.any() else 0
    share = np.stack([_soft(light[..., c], 3) for c in range(3)], -1)
    share /= np.maximum(share.sum(-1, keepdims=True), 1e-9)
    off = np.abs(share - np.stack([_usual(share[..., c]) for c in range(3)], -1)).max(-1)
    p = ((fine < flat * usual) & (off > hue) & lit).astype(np.uint8)
    p = cv2.morphologyEx(cv2.morphologyEx(p, cv2.MORPH_OPEN, _disc(3)), cv2.MORPH_CLOSE, _disc(4))
    n, which, about, _ = cv2.connectedComponentsWithStats(p, connectivity=8)
    good = (about[:, 4] >= least) & (about[:, 4] <= largest)
    good[0] = False
    for k in np.nonzero(good)[0]:
        x, y, w, h = about[k, :4]
        box = np.s_[max(y - 14, 0):y + h + 14, max(x - 14, 0):x + w + 14]
        its = which[box] == k
        near = (cv2.dilate(its.astype(np.uint8), _disc(12)) > 0) & (cv2.dilate(its.astype(np.uint8), _disc(5)) == 0)
        good[k] = near.any() and abs(float(np.median(stops[box][its]) - np.median(stops[box][near]))) < apart
    return good[which].astype(np.uint8), int(good.sum())


def _by_steps(light, good, near):
    """The light of the good px brought to every px: the nearest that has enough of them says it."""
    out, left = np.zeros_like(light), np.ones(good.shape, np.float32)
    for r in near:
        have = _soft(good, r)
        share = left * np.clip(have / .15, 0, 1)
        out += share[..., None] * np.stack([_soft(light[..., c] * good, r) for c in range(3)], -1) / np.maximum(have, 1e-4)[..., None]
        left = left - share
    return out / np.maximum(1 - left, 1e-4)[..., None], left


def _to_its_edge(light, p, reach=18):
    """The patch out to where its colour ends: a px beside it whose hue is nearer to its hue than to that of the skin round it."""
    far = cv2.dilate(p, _disc(reach))
    ring = ((cv2.dilate(p, _disc(2 * reach)) > 0) & (far == 0)).astype(np.float32)
    fine = np.stack([_soft(light[..., c], 1) for c in range(3)], -1)
    hue = fine / np.maximum(fine.sum(-1, keepdims=True), 1e-9)
    core = cv2.erode(p, _disc(2))
    its, _ = _by_steps(hue, (core if core.any() else p).astype(np.float32), (reach, 40))
    skin, _ = _by_steps(hue, ring, (2 * reach, 60))
    like = np.abs(hue - its).sum(-1) < np.abs(hue - skin).sum(-1)
    more = cv2.morphologyEx((like & (far > 0)).astype(np.uint8), cv2.MORPH_OPEN, _disc(2))
    n, which = cv2.connectedComponents(more | p)                       # only what hangs together with the patch
    return np.isin(which, np.unique(which[p > 0])).astype(np.uint8) if n > 1 else p


def mend(light, spots=None, flat=.45, hue=.05, least=80, largest=3000, apart=1.5, near=(2.5, 5, 10, 24, 60), rim=4.):
    """`spots`: (x, y, radius) each, in pixels of this picture; without them patches are looked for: `flat`, how much of the usual
    grain is left in one, `hue`, how far its colour stands off, as a share of its light, `least` and `largest`, its pixels, and
    `apart`, how many stops its light may stand off that of the skin. `near`: how far the skin is fetched from, the nearest first, so
    that the patch meets the very skin that lies at its rim. `rim`: how soft the edge is."""
    light = np.asarray(light, np.float32)
    n = np.maximum(light.mean(-1), 0)
    stops = np.log2(n + 2e-4)
    if spots is None:
        p, many = _found(light, stops, flat, hue, least, largest, apart)
    else:
        p, many = np.zeros(n.shape, np.uint8), len(spots)
        for x, y, r in spots:
            cv2.circle(p, (int(x), int(y)), int(r), 1, -1)
    if not p.any():
        return {'light': light.copy(), 'laid': np.zeros(n.shape, np.float32), 'patches': 0, 'nothing': 'no flat patch of another hue here'}
    p = cv2.dilate(_to_its_edge(light, p), _disc(1))
    laid = np.maximum(p, np.clip(2 * _soft(p, rim / 2), 0, 1) * (cv2.dilate(p, _disc(int(2 * rim))) > 0)).astype(np.float32)
    glint = n > 6 * np.maximum(cv2.medianBlur(n, 5), _soft(n, 24)) + 1e-3
    wide, left = _by_steps(light, ((p == 0) & ~glint).astype(np.float32), near)             # what the skin gives
    own = np.where(p[..., None] > 0, _by_steps(light, p.astype(np.float32), (2 * rim, 60))[0], wide)      # what the patch had
    laid = laid * (left < .5)
    out = light + (wide - own) * laid[..., None]
    out = np.where(p[..., None] > 0, np.maximum(out, .3 * wide), out)
    return {'light': np.where(laid[..., None] > 0, np.maximum(out, 0), light), 'laid': laid, 'patches': many}


SIZE, MID = 300, (150,) * 2


def _skin(seed=2):
    rng = np.random.default_rng(seed)
    grain = np.exp(cv2.GaussianBlur(rng.normal(size=(SIZE, SIZE)), (0, 0), 1.2) * .5).astype(np.float32)
    return np.float32([.02, .024, .012]) * grain[..., None]


def small():
    """A flat green patch takes the light and the hue of the skin, with no step at its rim; clean skin is not touched."""
    for seed in range(2, 12):
        whole = _skin(seed)
        light = whole.copy()
        at = cv2.circle(np.zeros((SIZE, SIZE), np.uint8), MID, 14, 1, -1) > 0
        light[at] = np.float32([.012, .05, .012])
        got = mend(light)
        core = cv2.erode(at.astype(np.uint8), _disc(4)) > 0
        off = lambda a: np.abs(a[core].mean(0) / whole.mean((0, 1)) - 1).max()
        assert got['patches'] == 1 and off(light) > .9 and off(got['light']) < .25, (got['patches'], off(got['light']))
        far = cv2.dilate(at.astype(np.uint8), _disc(24)) == 0
        assert (got['light'][far] == light[far]).all()
        step = lambda a: np.abs(np.diff(cv2.GaussianBlur(a[..., 1], (0, 0), 1.5)[150])).max()
        assert step(got['light']) < 2.2 * step(whole)
        clean = mend(whole)
        assert clean['patches'] == 0 and (clean['light'] == whole).all()
        named = mend(light, spots=[(*MID, 14)])
        assert off(named['light']) < .25


def harm():
    """A true smooth spot of another colour, as an eye or a wax gland, is taken for a fault and goes."""
    light = _skin()
    cv2.circle(light, MID, 16, (.05, .012, .01), -1)
    got = mend(light)
    assert got['light'][150, 150, 0] < .6 * light[150, 150, 0]
