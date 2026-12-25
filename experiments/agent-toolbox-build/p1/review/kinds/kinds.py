"""Six kinds of fault by the reviewer's hand, written before the lane's own kinds were read.

Each is a function (patch, strength, rng) -> (patch, size). `patch` is [401, 401, 3], codes 0 to 1, the place in its
middle. `strength` is 0, 1 or 2. What each kind is, and why it is fair, stands in kinds.md beside this file.
"""
import cv2
import numpy as np

HALF = 200


def _blob(radius, soft, rng):
    """A round-ish mask with a bent outline: no fault of a merge is a clean ellipse."""
    y, x = np.mgrid[-HALF:HALF + 1, -HALF:HALF + 1].astype(np.float32)
    angle = np.arctan2(y, x)
    edge = np.full(angle.shape, float(radius), np.float32)
    for n in (2, 3, 5):
        edge *= 1 + rng.uniform(.04, .14) * np.cos(n * angle + rng.uniform(0, 2 * np.pi))
    return np.clip((edge - np.hypot(x, y)) / soft + .5, 0, 1)[..., None]


def _blur(a, sigma):
    return cv2.GaussianBlur(a, (0, 0), sigma, borderType=cv2.BORDER_REFLECT)


def _lay(a, new, m):
    return np.clip(a + (new - a) * m, 0, 1).astype(np.float32)


def middle_size_lost(a, s, rng):
    """The sizes of detail from about 3 to 12 px are gone; the finest grain and the broad light still stand."""
    radius = (16, 24, 36)[s]
    fine, coarse = _blur(a, 1.2), _blur(a, 6.0)
    return _lay(a, a - (fine - coarse) * (.75, .9, 1.)[s], _blob(radius, 8, rng)), 2 * radius


def fine_beside_form(a, s, rng):
    """The finest detail was laid a few pixels beside the form that it belongs to."""
    radius, far = (20, 28, 40)[s], (1.6, 2.4, 3.6)[s]
    t = rng.uniform(0, 2 * np.pi)
    low = _blur(a, 2.2)
    move = np.float32([[1, 0, far * np.cos(t)], [0, 1, far * np.sin(t)]])
    fine = cv2.warpAffine(a - low, move, (a.shape[1], a.shape[0]), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REFLECT)
    return _lay(a, low + fine, _blob(radius, 6, rng)), 2 * radius


def comb_of_one_shot(a, s, rng):
    """One of the four shots stood about a pixel aside: each second sample of green steps to and fro along edges."""
    radius, much = (18, 26, 38)[s], (.8, 1.1, 1.5)[s]
    y, x = np.mgrid[:a.shape[0], :a.shape[1]]
    sites = ((x + y) % 2 == rng.integers(2)) if rng.random() < .5 else (y % 2 == rng.integers(2))
    along = np.float32([[1, 0, much], [0, 1, 0]]) if rng.random() < .5 else np.float32([[1, 0, 0], [0, 1, much]])
    aside = cv2.warpAffine(a, along, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    new = a.copy()
    new[..., 1] = np.where(sites, aside[..., 1], a[..., 1])
    new[..., 0] = np.where(sites, .5 * (a[..., 0] + aside[..., 0]), a[..., 0])
    return _lay(a, new, _blob(radius, 6, rng)), 2 * radius


def dim_skin_to_black(a, s, rng):
    """Dim skin went to exact black with the ground: only what was already dark, with the key's own short ramp."""
    radius, top = (14, 22, 34)[s], (.10, .15, .21)[s]
    light = _blur(a.max(2)[..., None], 1.0).reshape(a.shape[:2])
    m = _blob(radius, 4, rng)
    inside = m[..., 0] > .5
    top = max(top, min(.34, float(np.percentile(light[inside], (12, 16, 22)[s]))))      # the darkest skin of this place
    keep = np.clip((light - .7 * top) / (.3 * top), 0, 1)[..., None]
    if (light[inside] > .035).mean() < .6 or (light[inside] < .85 * top).sum() < 40:
        return a, 2 * radius                        # ground already, or no dim skin: nothing changes, no place is taken
    return _lay(a, a * keep, m), 2 * radius


def worms(a, s, rng):
    """Grain smoothed along itself and sharpened again: it lies in short curved strokes instead of points."""
    radius, long = (20, 30, 42)[s], (7, 9, 13)[s]
    low = _blur(a, 3.0)
    grain = a - low
    grey = grain.mean(2)
    best, chosen = np.full(grey.shape, -1, np.float32), grain.copy()
    for t in np.arange(12) * np.pi / 12:
        k = np.zeros((long, long), np.float32)
        c = (long - 1) / 2
        d = np.array([np.cos(t), np.sin(t)]) * c
        cv2.line(k, tuple(int(round(v)) for v in (c - d[0], c - d[1])), tuple(int(round(v)) for v in (c + d[0], c + d[1])), 1.)
        k /= k.sum()
        size = _blur(np.abs(cv2.filter2D(grey, -1, k, borderType=cv2.BORDER_REFLECT)), 1.)
        take = size > best
        best = np.where(take, size, best)
        chosen = np.where(take[..., None], cv2.filter2D(grain, -1, k, borderType=cv2.BORDER_REFLECT), chosen)
    m = _blob(radius, 8, rng)
    inside = m[..., 0] > .5
    gain = np.clip(grain[inside].std() / max(chosen[inside].std(), 1e-5), 1, 2.6)
    return _lay(a, low + chosen * gain, m), 2 * radius


def cover_turned_round(a, s, rng):
    """A cover took its skin half a turn round: the light on every pit and bump comes from the wrong side."""
    radius = (12, 18, 27)[s]
    low = _blur(a, 9.0)
    turned = (a - low)[::-1, ::-1]
    return _lay(a, low + turned, _blob(radius, 5, rng)), 2 * radius


KINDS = {
    'a middle size of detail lost': middle_size_lost,
    'fine detail beside its form': fine_beside_form,
    'a comb from one moved shot': comb_of_one_shot,
    'dim skin gone to black': dim_skin_to_black,
    'grain drawn into worms': worms,
    'a cover turned half round': cover_turned_round,
}
