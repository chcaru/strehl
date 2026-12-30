"""Every bright scale, flake or glint as a thing with a place, a size and a light: to count them, or to dim or lift them all.

    got = things_tree(light)                        # finds and counts
    got['things'], got['list'], got['which']        # how many; x, y, px, stops over what lies round it; the thing of each pixel
    got = things_tree(light, gain=.5)               # and gives each of them half its light, the skin between them untouched

From tree.py of the weevil, which kept every level of light in one tree and needed a library that this shelf has not. A thing here is what
stands `over` stops above the light that leads to it: raised water that runs down from every side leaves it dry.
"""
import cv2
import numpy as np


def things_tree(light, gain=1., over=1., least=5, most=.02):
    """`over`: how many stops a thing stands over what lies round it. `least`: its pixels, `most`: the largest, as a share of the picture."""
    light = np.asarray(light, np.float32)
    n = cv2.GaussianBlur(np.maximum(light.mean(-1), 0), (0, 0), .7, borderType=cv2.BORDER_REFLECT)
    dim = max(float(np.median(n)) * .05, 1e-6)
    v = np.log2(n + dim)
    floor = v - over
    k = np.ones((3, 3), np.uint8)
    for _ in range(max(v.shape)):                                    # led up again under the picture itself, until nothing moves
        up = np.minimum(cv2.dilate(floor, k), v)
        if np.abs(up - floor).max() < 1e-4:
            break
        floor = up
    stands = v - floor                                               # 0 on skin, up to `over` on a thing
    m, which, about, mid = cv2.connectedComponentsWithStats((stands > .6 * over).astype(np.uint8), connectivity=8)
    peak = np.zeros(m, np.float32)
    np.maximum.at(peak, which.ravel(), stands.ravel())
    good = (about[:, 4] >= least) & (about[:, 4] <= most * n.size) & (peak > .95 * over)
    good[0] = False
    named = np.cumsum(good) * good
    which = named[which].astype(np.int32)
    round_it = cv2.erode(v, np.ones((9, 9), np.uint8))
    rows = [[int(mid[i][0]), int(mid[i][1]), int(about[i, 4]), round(float((v - round_it)[int(mid[i][1]), int(mid[i][0])]), 1)] for i in np.nonzero(good)[0]]
    out = {'things': len(rows), 'list': sorted(rows, key=lambda r: -r[2]), 'which': which}
    if not rows:
        out['nothing'] = f'nothing here stands {over:g} stops over what lies round it'
    if gain != 1:
        whole = cv2.dilate((which > 0).astype(np.uint8), k) > 0
        share = np.where(whole, np.clip(stands / (.6 * over), 0, 1), 0)
        out['light'] = light * (np.float32(gain) ** share)[..., None]
    return out


SIZE = 400


def _made(seed=2):
    """(Skin with thirty flakes of three sizes, where they are.)"""
    rng = np.random.default_rng(seed)
    grain = np.exp(cv2.GaussianBlur(rng.normal(size=(SIZE, SIZE)), (0, 0), 1.2) * .3).astype(np.float32)
    light, at = np.float32([.02, .024, .015]) * grain[..., None], np.zeros((SIZE, SIZE), np.int32)
    places = rng.permutation(36)[:30]
    for k, p in enumerate(places):
        x, y = 35 + 65 * (p % 6) + int(rng.integers(-9, 10)), 35 + 65 * (p // 6) + int(rng.integers(-9, 10))
        cv2.ellipse(at, (x, y), ((4, 3), (8, 5), (14, 9))[k % 3], float(rng.uniform(0, 180)), 0, 360, k + 1, -1)
    light[at > 0] *= 10
    return light, at


def small():
    """Of thirty flakes of three sizes 28 or more are found and 2 or fewer are false. Dimmed by half they fall by half, and the skin stays."""
    for seed in (2, 3, 4):
        light, at = _made(seed)
        got = things_tree(light, gain=.5)
        found = sum((got['which'][at == k + 1] > 0).mean() > .5 for k in range(30))
        false = sum(not (at[got['which'] == k + 1] > 0).any() for k in range(got['things']))
        assert found >= 28 and false <= 2, (seed, found, false)
        core = cv2.erode((at > 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        share = got['light'][core].mean() / light[core].mean()
        assert .45 < share < .55, share
        off = cv2.dilate((at > 0).astype(np.uint8), np.ones((7, 7), np.uint8)) == 0
        assert np.abs(got['light'][off] / light[off] - 1).mean() < .01


def harm():
    """An eye that is bright and small enough is a thing like any other, and is dimmed with the scales."""
    light, _ = _made()
    cv2.circle(light, (SIZE - 30, SIZE - 30), 14, (.4, .4, .4), -1)
    assert things_tree(light, gain=.5)['light'][SIZE - 30, SIZE - 30].mean() < .3
