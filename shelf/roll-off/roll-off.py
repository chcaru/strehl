"""The brightest light led up to white instead of cut off: a soft shoulder, and the colour fades as the light goes over white.

    got = roll_off(light, white=1.)      # white: the light that the picture shows as white
    got['light']                         # nowhere over `white`; all light under the knee is untouched

From grade.py of the black jewel beetle, its fade alone. Strehl's Develop has a shoulder of its own: look there first, this one is for a
picture that is finished by hand. Where metal turns pale by it, `pure` goes after it.
"""
import numpy as np


def roll_off(light, white=1., knee=.8, over=4.):
    """`knee`: from which share of white on light is led in. `over`: at how many times white all colour is gone."""
    light = np.asarray(light, np.float32)
    top = light.max(-1)
    start = knee * white
    up = top > start
    if not up.any():
        return {'light': light.copy(), 'nothing': f'no light over {start:.3g} here'}
    t = top[up]
    level = start + (white - start) * (1 - np.exp(-(t - start) / (white - start)))
    s = np.clip((t / white - knee) / (over - knee), 0, 1)
    fade = (s * s * (3 - 2 * s))[:, None]
    out = light.copy()
    out[up] = light[up] / t[:, None] * level[:, None] * (1 - fade) + level[:, None] * fade
    return {'light': out, 'share that was led in': float(up.mean())}


def small():
    """One colour from a half of white to eight times: no step at the knee, the order of light is kept, white from four times on."""
    ramp = np.linspace(.5, 8, 4000, dtype=np.float32)[None, :, None] * np.float32([1, .3, .05])
    out = roll_off(np.repeat(ramp, 4, 0))['light'][0]
    under = ramp[0, :, 0] <= .8
    assert (out[under] == ramp[0][under]).all()
    assert (np.diff(out[:, 0]) >= -1e-6).all() and (np.diff(out.sum(-1)) >= -1e-5).all()
    slope = np.diff(out, axis=0)
    at = int(under.sum())
    assert np.abs(slope[at - 2:at + 2] - slope[at - 40:at - 38].mean(0)).max() < .1 * slope[at - 40, 0]
    white = ramp[0, :, 0] >= 4
    assert (out[white].min(-1) > .95 * out[white].max(-1)).all() and out.max() <= 1


def harm():
    """Coloured metal that is meant to be bright turns pale: a gold mirror at three times white loses most of its colour."""
    gold = np.full((8, 8, 3), 1, np.float32) * np.float32([3, 2, .6])
    out = roll_off(gold)['light'][0, 0]
    assert out.min() / out.max() > 2 * .6 / 3
