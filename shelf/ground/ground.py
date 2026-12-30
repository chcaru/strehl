"""The black ground's own light taken off, and another colour laid there if one is named. The animal keeps its light.

    got = ground(light)                            # the ground comes to 0
    got = ground(light, colour=(.02, .02, .03))    # or to a colour, in linear light
    got['light'], got['is_ground'], got['its_light']

From the ground.py of the green scarab, which only measured. The ground is what is dark, even and large: it is looked for in the
darkest twentieth of the picture, and where that is no even area it says so and changes nothing. For a whole photograph try the
ground key of Strehl first, or outline, which knows the animal's shape.
"""
import cv2
import numpy as np


def _soft(a, r):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(r), borderType=cv2.BORDER_REFLECT)


def ground(light, colour=(0, 0, 0), above=5., reach=40, least=.02, dark=.2):
    """`above`: how many times its own unevenness something must stand over the ground to belong to the animal. `reach`: over how many
    pixels the ground's light may change. `least`: the share of the picture that has to be ground, and `dark`: how dark it has to be, as
    a share of the bright parts of the picture. Else nothing is done."""
    light = np.asarray(light, np.float32)
    top = _soft(light.max(-1), 1.2)
    least_lit = top <= np.percentile(top, 5)
    level = float(np.median(top[least_lit]))
    uneven = max(1.4826 * float(np.median(np.abs(top[least_lit] - level))), .1 * abs(level), 2e-5)
    near = (top < level + above * uneven).astype(np.uint8)
    near = cv2.morphologyEx(near, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    n, which, about, _ = cv2.connectedComponentsWithStats(near, connectivity=4)
    good = about[:, 4] >= max(least * near.size, 400)
    good[0] = False
    good &= level < dark * float(np.percentile(top, 90))
    is_ground = good[which]
    if not is_ground.any():
        return {'light': light.copy(), 'is_ground': np.zeros(top.shape, np.float32), 'its_light': [0., 0., 0.],
                'nothing': 'no even dark ground here'}
    g = is_ground.astype(np.float32)
    have = np.maximum(_soft(g, reach), 1e-3)
    own = np.stack([_soft(light[..., c] * g, reach) for c in range(3)], -1) / have[..., None]
    share = np.clip(_soft(cv2.dilate(g, np.ones((3, 3))), 1.5) * 1.6 - .3, 0, 1)
    share = np.maximum(share * (top < level + 2 * above * uneven), g)
    out = light - own * share[..., None]
    out = np.where(is_ground[..., None], 0, np.maximum(out, np.minimum(light, 0))) + np.float32(colour) * share[..., None]
    return {'light': out.astype(np.float32), 'is_ground': share, 'its_light': [float(v) for v in np.median(light[is_ground], 0)],
            'share of the picture': float(is_ground.mean())}


SIZE, MID = 400, (200,) * 2


def _made(level=.004, seed=4):
    rng = np.random.default_rng(seed)
    light = np.float32([.6, .8, 1.3]) * level + rng.normal(0, .0002, (SIZE, SIZE, 3)).astype(np.float32)
    cv2.circle(light, MID, 110, (.08, .1, .05), -1)
    light[60:90, 198:202] = .05                                    # a hair on the ground
    return light


def small():
    """A blue ground comes to 0, the animal and a hair keep their light, and skin without a ground is not touched."""
    for seed in range(2, 12):
        light = _made(seed=seed)
        got = ground(light)
        out = got['light']
        assert np.abs(out[:40, :40]).max() == 0 and light[:40, :40].mean() > .003
        assert np.abs(out[150:250, 150:250] - light[150:250, 150:250]).max() == 0
        assert (out[65:85, 198:202] > .9 * light[65:85, 198:202]).all()
        red = ground(light, colour=(.1, 0, 0))['light']
        assert np.allclose(red[:40, :40], np.float32([.1, 0, 0]))
        rng = np.random.default_rng(seed)                                 # skin all over, nothing even
        skin = (.05 * np.exp(cv2.GaussianBlur(rng.normal(size=(SIZE, SIZE)), (0, 0), 6) * 6)).astype(np.float32)[..., None] * np.ones(3, np.float32)
        assert (ground(skin)['light'] == skin).all()


def harm():
    """Skin as dark and as even as the ground goes with it: a black wing case loses its edge."""
    light = _made()
    light[220:300, 120:280] = light[:80, :160]
    got = ground(light)
    assert np.abs(got['light'][240:280, 150:250]).max() == 0
