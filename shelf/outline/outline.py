"""The subject cut from a dark ground, with its hairs: 1 on the subject, 0 on the ground, and between them at a soft edge.

    got = outline(light)                 # a picture of the whole subject, from 0 to 1, on a dark ground
    got['mask'], got['light']            # the mask, and the picture with the ground laid to black under it
    got['unsure']                        # how many places it is not sure of. Look at them before anything is cut

From mask.py of the black jewel beetle, which was typed for that one animal. The bench has a call for all of them since, outline(), and
this is that call. On a whole photograph use the call itself: outline(S) names the places that it is not sure of, one by one.
"""
import numpy as np


def outline(light):
    """`light`: a whole subject in linear light. Where the ground is not dark the call refuses, and so does this."""
    from bench import outline as drawn
    light = np.asarray(light, np.float32)
    top = max(float(np.percentile(light[::2, ::2], 99.9)), 1e-6)
    got = drawn(np.clip(light / top, 0, 1))
    a = np.asarray(got.alpha, np.float32)
    a /= 255 if a.max() > 1 else 1
    return {'light': light * a[..., None], 'mask': a, 'unsure': len(got.unsure), 'share of the picture': float(a.mean())}


SIZE = 800


def _made(seed=3):
    """(A disc of skin with twelve hairs on black, where it is, where each hair is.)"""
    import cv2
    rng = np.random.default_rng(seed)
    at, hairs = np.zeros((SIZE, SIZE), np.uint8), []
    mid = SIZE // 2
    cv2.circle(at, (mid, mid), 200, 1, -1)
    for turn in np.arange(12) * np.pi / 6:
        one = np.zeros_like(at)
        a, b = ([int(mid + r * f(turn)) for f in (np.cos, np.sin)] for r in (200 - 4, 200 + 60))
        cv2.line(one, a, b, 1, 3, cv2.LINE_8)
        hairs.append((one > 0) & (at == 0))
    grain = np.exp(cv2.GaussianBlur(rng.normal(size=(SIZE, SIZE)), (0, 0), 1.2) * .5)
    cover = cv2.GaussianBlur((at + sum(h.astype(np.uint8) for h in hairs) > 0).astype(np.float32), (0, 0), .7)
    light = np.float32([.2, .25, .15]) * (grain * cover)[..., None] + np.abs(rng.normal(0, .00004, (SIZE, SIZE, 3)))       # a step or two of a sensor
    return light.astype(np.float32), at > 0, hairs


def small():
    """A disc with twelve hairs: nearly all of it and eleven hairs are covered, and under a hundredth of the ground is taken in."""
    import cv2
    light, disc, hairs = _made()
    mask = outline(light)['mask'] > .5
    assert mask[disc].mean() > .99
    assert sum(mask[h].mean() > .5 for h in hairs) >= 11, [round(float(mask[h].mean()), 2) for h in hairs]
    far = cv2.dilate((disc | np.any(hairs, 0)).astype(np.uint8), np.ones((5, 5))) == 0
    assert mask[far].mean() < .01


def harm():
    """Dust that touches the subject is taken for a part of it, and stays in the picture."""
    import cv2
    light, disc, _ = _made()
    mid = SIZE // 2
    cv2.circle(light, (mid + 212, mid + 100), 18, (.3, .3, .3), -1)
    got = outline(light)
    assert got['mask'][mid + 100, mid + 212] > .5
