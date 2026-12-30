"""What blur of the sharp pair cannot explain: the rests of line 1.1.   python -B rests.py   tries the functions on made arrays, no picture is opened.

A plane far off lacks the sharp drawing and may have a light of its own depth. N is the mean of the near pair, B its forms blurred by 1, 2, 4 and 8 px, each less N, a blur of 6 px taken off. The rest of a
difference is that difference less the sum of the four that fits it best in the box, each colour by itself. All arrays here: rows, columns, colours; the box is what is left when EDGE px are cut off each side."""
import re
import sys

sys.path.insert(0, 'C:/strehl-scratch/impl/root')
import memguard                                                                 # noqa: E402

if __name__ == '__main__':
    memguard.limit(2.5)
import cv2                                                                      # noqa: E402
import numpy as np                                                              # noqa: E402

EDGE, LIKE, HIGH, FLOOR, FAR = 25, .7, .5, 6, 12
SHIFTS = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
blur = lambda v, s: cv2.GaussianBlur(np.float32(v), (0, 0), s)
calm = lambda v: np.float32(v) - blur(v, 6)
inner = lambda v, i=0, j=0: v[EDGE + i:v.shape[0] - EDGE + i, EDGE + j:v.shape[1] - EDGE + j]


def base(N):
    """Of each colour an orthonormal base of the four blurred forms of N in the box."""
    four = [inner(calm(blur(N, s) - N)) for s in (1, 2, 4, 8)]
    return [np.linalg.qr(np.stack([v[..., q].ravel() for v in four], 1).astype(np.float64))[0] for q in range(N.shape[2])]


def rest(v, B):
    """The rest of a difference in the box."""
    out = np.array(v, np.float64)
    for q, b in enumerate(B):
        a = out[..., q].ravel()
        out[..., q] = (a - b @ (b.T @ a)).reshape(v.shape[:2])
    return np.float32(out)


def height(r, near, slopes):
    """How high a rest stands, in steps of the finished file, after a blur of 1 px. near: the light in the box."""
    a = np.maximum(near, 0)
    return float(np.abs(blur((np.cbrt(np.maximum(a + r, 0)) - np.cbrt(a)) * slopes, 1)).max())


def ask(cube, N, E, out=(), whole=False):
    """Of each plane its best likeness to E at nine shifts, the height there, and whether it holds it: likeness .7 and height .5 or more. By the rests; `whole`: as they stand. `out`: planes that are not asked."""
    B, Nc = [] if whole else base(N), inner(calm(N))
    E = rest(E, B)
    size = np.sqrt((E ** 2).sum())
    like, high, holds = np.full(len(cube), -1.), np.zeros(len(cube)), np.zeros(len(cube), bool)
    for k in range(len(cube)):
        if k in out:
            continue
        v = calm(np.array(cube[k]))
        for s in SHIFTS:
            e = rest(inner(v, *s) - Nc, B)
            n = np.sqrt((e ** 2).sum())
            a, b = float((e * E).sum() / max(n * size, 1e-12)), float(n / max(size, 1e-12))
            holds[k] |= a >= LIKE and b >= HIGH
            if a > like[k]:
                like[k], high[k] = a, b
    return like, high, holds


def far(cube, pair, slopes):
    """The planes 20 or more from the pair whose own rest stands at 12 steps or more in that plane and in the next: [(index, the lower of the two heights)]."""
    N = np.array((cube[pair[0]] + cube[pair[1]]) / 2)
    B, Nc, near = base(N), inner(calm(N)), inner(N)
    tall = [height(rest(inner(calm(np.array(v))) - Nc, B), near, slopes) if min(abs(k - q) for q in pair) >= 20 else 0. for k, v in enumerate(cube)]
    return [(k, round(min(a, b), 1)) for k, (a, b) in enumerate(zip(tall, tall[1:])) if min(a, b) >= FAR]


def lines(text):
    """The text of a json file with its innermost lists on one line each."""
    for _ in range(2):
        text = re.sub(r'\[\s*([^\[\]{}]*?)\s*\]', lambda m: '[' + re.sub(r'\s*\n\s*', ' ', m.group(1)) + ']', text)
        text = re.sub(r'\[\s*((?:\[[^\[\]{}\n]*\],?\s*)+)\]', lambda m: '[' + re.sub(r'\s*\n\s*', ' ', m.group(1)).strip() + ']', text)
    return text


if __name__ == '__main__':
    rng, H, slopes = np.random.default_rng(6), 2 * EDGE + 21, np.full(3, 60., np.float32)
    for light, half in ((0, 1), (25, 1), (25, .5), (40, .5)):
        right = other = found = low = 0
        for n in range(30):
            skin = blur(rng.normal(size=(H, H, 3)), .8) + 2 * blur(rng.normal(size=(H, H, 3)), 2)
            skin = 180 + skin * 12 / skin.std()
            i, j = np.indices((H, H))
            x, y = rng.uniform(-10, 10, 2) + H / 2
            noise = lambda: blur(rng.normal(size=(H, H, 3)), .5) * 2.5
            plane = lambda r: blur(skin, r / 2) + light * np.clip(r + .5 - np.hypot(i - y, j - x - r * .8), 0, 1)[..., None] + noise()
            cube = np.stack([(np.maximum(v, 1) / 60) ** 3 for v in [skin + noise(), skin + noise(), *(plane(r) for r in (8, 14, 20, 20.5, 26, 32))]]).astype(np.float32)
            N = (cube[0] + cube[1]) / 2
            E = half * (inner(calm((cube[4] + cube[5]) / 2)) - inner(calm(N)))
            stands = height(rest(E, base(N)), inner(N), slopes)
            like, high, holds = ask(cube, N, E, (0, 1))
            low += stands < FLOOR
            right += int(like.argmax()) in (4, 5) and holds[4:6].any() and stands >= FLOOR
            other += bool(holds[[2, 7]].any()) and stands >= FLOOR
            found += stands >= FAR
        print(f'light {light} steps, height {half}: rest under {FLOOR} steps {low} of 30; the right plane held and likeliest {right}; a plane 12 off held {other}; rest of 12 or more {found}')
