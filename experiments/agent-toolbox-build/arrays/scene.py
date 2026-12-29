"""The drawn scene of lines.md, and how a merge of it is measured. All in floats, in steps over black; the truth is known at each pixel."""
import cv2
import numpy as np

W, H, N, SIDE = 1400, 1000, 24, 160
GROUND, WHITE, GAIN, READ = np.array([800, 1500, 1000.]), 14848, .404, 1.334
TILES = [(35 + 195 * i, 20 + 180 * j) for j in range(4) for i in range(7)]      # upper left corners
SHARP = [int(v) for v in np.random.default_rng(40).permutation(N)] + [5, 11, 17, 8]     # the plane that each is sharp in
COLOURS = [(1, 1, 1)] * N + [(0, 0, 1), (0, 0, 1), (1, 0, 0), (0, 1, 0)]
STRIP = np.s_[780:980, 12:-12]                                                   # even ground, 60 px or more from any tile
OUT = 40                                                                         # px drawn beyond the picture


def soft(a, s):
    return cv2.GaussianBlur(np.ascontiguousarray(a, np.float32), (0, 0), s) if s else np.asarray(a, np.float32)


def fine(a):
    """What a blur of 3 px takes off."""
    return a - soft(a, 3)


def _texture(seed):
    t = soft(np.random.default_rng(seed).standard_normal((SIDE, SIDE)), 1)
    return .12 * t / t.std()


def clean(k, edge=False, tiles=range(len(TILES)), beyond=0):
    """Plane k without noise; k None: everything sharp at once, which is the truth. `edge`: one tile more, across the left edge in the strip, sharp in plane 12."""
    light = np.ones((H + 2 * OUT, W + 2 * OUT, 3), np.float32)
    some = [(TILES[t], SHARP[t], COLOURS[t], t) for t in tiles] + ([((-80, 800), 12, (1, 1, 1), 99)] if edge else [])
    for (x, y), sharp, colours, seed in some:
        patch = cv2.copyMakeBorder(_texture(seed), OUT, OUT, OUT, OUT, cv2.BORDER_CONSTANT, value=0)
        patch = soft(patch, 0 if k is None else 1.2 * abs(k - sharp))
        y0, x0 = max(y, 0), max(x, 0)                                            # what of the patch lies on the drawn ground
        at = patch[y0 - y:, x0 - x:]
        its = light[y0:y0 + at.shape[0], x0:x0 + at.shape[1]]
        its += at[:its.shape[0], :its.shape[1], None] * np.float32(colours)
    light *= np.float32(GROUND)
    return light if beyond else light[OUT:-OUT, OUT:-OUT]


def noisy(light, lot, smoothed=0):
    noise = lot.standard_normal(light.shape, np.float32) * np.sqrt(GAIN * light + READ ** 2)
    return (light + soft(noise, smoothed)).astype(np.float32)


def scene(seed=1, planes=range(N), smoothed=0):
    """The planes with their noise, one by one: each has a lot of its own, so the same plane is the same whatever is drawn before it."""
    for k in planes:
        yield noisy(clean(k), np.random.default_rng([seed, k]), smoothed)


def average(planes):
    total, n = 0., 0
    for p in planes:
        total, n = total + p.astype(np.float64), n + 1
    return total / n


# ---- line 1 ----

def ground(light, mean, cut=None):
    """For each colour: (a) the spread over that of the average, (b) the same after a smoothing of 4 px, (c) the mean less the truth, in standard errors and in parts of the light.
    Without `cut` it is the strip as it stands now: line 11 moves it."""
    out, cut = [], STRIP if cut is None else cut
    for c in range(3):
        its, base = (np.asarray(v[cut][..., c] - GROUND[c], np.float64) for v in (light, mean))
        error = its.std() / np.sqrt(its.size)
        out.append((its.std() / base.std(), soft(its, 4).std() / soft(base, 4).std(), its.mean() / error, its.mean() / GROUND[c]))
    return np.array(out)


# ---- line 2 ----

def inner(tile, by=20):
    x, y = TILES[tile]
    return np.s_[y + by:y + SIDE - by, x + by:x + SIDE - by]


def slopes(light, tiles=range(N), sharp=SHARP):
    """[tile, colour]: the share of the sharp plane's fine detail that the light holds; and what is left when that is taken off, its spread."""
    held, rest = np.zeros((len(tiles), 3)), np.zeros((len(tiles), 3))
    for n, t in enumerate(tiles):
        truth = clean(sharp[t], tiles=[t])[inner(t)]
        for c in range(3):
            a, b = fine(np.ascontiguousarray(light[inner(t)][..., c])), fine(np.ascontiguousarray(truth[..., c]))
            power = float((b * b).sum())
            held[n, c] = float((a * b).sum()) / power if power > 1e-3 else np.nan
            rest[n, c] = (a - (0 if np.isnan(held[n, c]) else held[n, c]) * b).std()
    return held, rest


def ring(light, truth, tiles=range(N), c=1):
    """The mean of light less truth by the distance from a tile's edge, 20 px without to 20 px within, in steps of 2 px; and the spread of it there."""
    y, x = np.mgrid[:H, :W]
    off = light[..., c] - truth[..., c]
    sums = np.zeros((20, 3))
    for t in tiles:
        x0, y0 = TILES[t]
        cut = np.s_[max(y0 - 20, 0):y0 + SIDE + 20, max(x0 - 20, 0):x0 + SIDE + 20]
        inside = np.minimum(np.minimum(x[cut] - x0, x0 + SIDE - 1 - x[cut]), np.minimum(y[cut] - y0, y0 + SIDE - 1 - y[cut]))
        bin_ = np.clip((inside + 20) // 2, 0, 19)
        for k, v in enumerate((np.ones_like(off[cut]), off[cut], off[cut] ** 2)):
            sums[:, k] += np.bincount(bin_.ravel(), v.ravel(), 20)
    mean = sums[:, 1] / sums[:, 0]
    return mean, np.sqrt(sums[:, 2] / sums[:, 0] - mean ** 2)


# ---- line 11 ----

def rows(seed=7):
    """The placement that brings each plane back: grow, dx, dy."""
    lot = np.random.default_rng(seed)
    return [(1 + .0004 * (k - 12), *lot.uniform(-6, 6, 2)) for k in range(N)]


def moved(k, row, lot):
    """Plane k as it lies before that row brings it back: what stands at p in the picture stands at (p - middle - d) / grow + middle in the plane."""
    grow, dx, dy = row
    mx, my = (W - 1) / 2, (H - 1) / 2
    at = np.float32([[grow, 0, OUT + mx - grow * mx + dx], [0, grow, OUT + my - grow * my + dy]])
    light = cv2.warpAffine(clean(k, edge=True, beyond=1), at, (W, H), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP)
    return noisy(light, lot)
