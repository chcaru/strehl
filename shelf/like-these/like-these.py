"""A few touches in, a soft mask of places like them out: a kind of skin, foot pads, tufts, one sort of scale.

    got = like_these(light, touches=[(x, y), (x2, y2)])
    got = like_these(light, touches=[...], others=[(x3, y3)])     # and what it must not take
    got['mask'], got['why']                                       # 0 to 1, and what the touched places have in common

From like.py of the Cyphogastra. A place is told by nine traits: its light, the light round it, its sparkle, fine and coarse grain, and its
colour near and wide. Without `others` it holds the touches against the rest of the picture. In a finished photograph, field(S,
'mask') of the bench names a part that is known already.
"""
import cv2
import numpy as np

NAMES = ('light', 'light round it', 'sparkle', 'fine grain', 'coarse grain', 'purity', 'purity round it', 'red against green', 'blue against green')


def _traits(v, floor=2e-4):
    y = np.maximum(v @ np.float32([.2126, .7152, .0722]), 0)
    g = np.log2(y + floor).astype(np.float32)
    blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REFLECT)
    near, wide, far = blur(g, 2), blur(g, 6), blur(g, 18)
    o = np.maximum(v, 0)
    c = blur(o, 2) + floor
    c = c / c.sum(-1, keepdims=True)
    a, b = c[..., 0] - c[..., 1], c[..., 2] - c[..., 1]
    return np.stack([near, far, np.log2(blur(y, 6) + floor) - wide, np.sqrt(blur((g - near) ** 2, 4)), np.sqrt(blur((near - wide) ** 2, 10)),
                     np.hypot(a, b), np.hypot(blur(a, 8), blur(b, 8)), 3 * a, 3 * b], -1).astype(np.float32)


def _taken(f, places, r):
    out = []
    for x, y in places:
        x, y = int(round(x)), int(round(y))
        c = f[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, f.shape[-1])
        if not len(c):
            raise ValueError(f'the touch ({x}, {y}) lies outside this picture')
        out.append(c[np.linspace(0, len(c) - 1, min(len(c), 60)).astype(int)])
    return np.concatenate(out)


def like_these(light, touches, others=None, r=4, sharp=4., seed=0):
    """`touches`: (x, y) each, in pixels here. `others`: places of another kind. `r`: how far round a touch it looks. `sharp`: how
    quickly the mask goes from 0 to 1."""
    light = np.asarray(light, np.float32)
    f, rng = _traits(light), np.random.default_rng(seed)
    yes = _taken(f, touches, r)
    if others:
        no = _taken(f, others, r)
    else:                                                          # the half of the picture that is least like the touches
        some = f[::8, ::8].reshape(-1, f.shape[-1])
        away = np.abs((some - np.median(yes, 0)) / (some.std(0) + 1e-6)).max(-1)
        no = some[away >= np.median(away)]
        no = no[rng.permutation(len(no))[:400]]
    x = np.concatenate([yes, no])
    t = np.concatenate([np.full(len(yes), 1 / len(yes)), np.full(len(no), 1 / len(no))])
    z = np.concatenate([np.ones(len(yes)), -np.ones(len(no))])
    mid, wide = x.mean(0), x.std(0) + 1e-6
    q = ((x - mid) / wide).astype(np.float32)
    d = np.sqrt(((q[:, None] - q[None]) ** 2).sum(-1))
    turn = rng.normal(size=(f.shape[-1], 300)).astype(np.float32) / max(float(np.median(d)), 1e-3)
    phase = rng.uniform(0, 2 * np.pi, 300).astype(np.float32)
    seen = lambda a: np.hstack([np.cos(a @ turn + phase) * (2 / 300) ** .5, np.ones((len(a), 1), np.float32)])
    p = seen(q)
    k = np.linalg.solve((p.T * t) @ p + .004 * np.eye(301), (p.T * t) @ z).astype(np.float32)
    flat, out = f.reshape(-1, f.shape[-1]), np.empty(f.shape[0] * f.shape[1], np.float32)
    for i in range(0, len(flat), 200_000):
        out[i:i + 200_000] = seen((flat[i:i + 200_000] - mid) / wide) @ k
    mask = 1 / (1 + np.exp(-sharp * out)).reshape(f.shape[:2])
    gap = (np.median(yes, 0) - np.median(no, 0)) / np.sqrt(yes.var(0) / 2 + no.var(0) / 2 + 1e-9)
    why = [f"{NAMES[i]}: {'higher' if gap[i] > 0 else 'lower'}" for i in np.argsort(-np.abs(gap))[:3]]
    return {'mask': mask.astype(np.float32), 'why': why, 'share of the picture': round(float((mask > .5).mean()), 4)}


SIZE = 400


def _made(seed=2):
    """Two skins side by side: one dark, even and green, the other a little lighter, rough and red."""
    rng = np.random.default_rng(seed)
    a, b = (np.exp(cv2.GaussianBlur(rng.normal(size=(SIZE, SIZE)), (0, 0), s) * k)[..., None] for s, k in ((1.2, .3), (2.5, 1.5)))
    left = np.arange(SIZE)[None, :, None] < SIZE // 2
    return np.where(left, np.float32([.02, .03, .015]) * a, np.float32([.05, .03, .02]) * b).astype(np.float32)


def small():
    """Three touches in one of two skins: more than nine tenths of it are taken, and less than a tenth of the other."""
    m = SIZE // 2
    for seed in (2, 3, 4):
        for others in (None, [(m + 80, m), (m + 140, m - 90)]):
            mask = like_these(_made(seed), [(m - 60, m), (m - 120, m + 90), (m - 90, m - 100)], others)['mask'] > .5
            assert mask[:, :m - 20].mean() > .9 and mask[:, m + 20:].mean() < .1, (seed, mask[:, :m - 20].mean(), mask[:, m + 20:].mean())


def harm():
    """A loose fibre has the light, the colour and the width of a hair: a touch on hairs takes the fibre with them."""
    light, m = np.full((SIZE, SIZE, 3), .01, np.float32), SIZE // 2
    light *= np.exp(np.random.default_rng(1).normal(0, .05, (SIZE, SIZE, 1))).astype(np.float32)
    for y in (m - 60, m, m + 60):
        cv2.line(light, (40, y), (m - 40, y), (.3, .28, .25), 5)
    cv2.line(light, (m + 80, m - 60), (m + 80, m + 60), (.3, .28, .25), 5)
    assert like_these(light, [(80, m), (120, m)])['mask'][m, m + 80] > .5
