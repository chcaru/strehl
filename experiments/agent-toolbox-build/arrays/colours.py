"""What the merge keeps of detail that lies in one colour alone. Three textures side by side, the same one: in red, in green, in blue. Then a ladder: detail in
red or in blue, with the same detail in green at a part of its strength.

Run from the repository, BENCH_STORE and BENCH_PROGRAM set: python experiments/agent-toolbox-build/arrays/colours.py [a new folder for the pictures]"""
import pathlib
import sys

import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
from bench import finish, fold, stack_from, why                         # noqa: E402

GROUND, WHITE, GAIN, READ = np.array([800, 1500, 1000.]), 14848, .404, 1.334
SIDE, PLANES, SHARP = 160, 12, (3, 6, 9)


def soft(a, s):
    return cv2.GaussianBlur(a, (0, 0), s) if s else a


def texture(seed):
    t = soft(np.random.default_rng(seed).standard_normal((SIDE, SIDE)), 1)
    return .12 * t / t.std()


def scene(shares, seed=1):
    """(planes with noise, planes without). `shares`: for each tile its strength in red, green and blue. Tile k is sharp in plane SHARP[k % 3]."""
    lot, clean = np.random.default_rng(seed), []
    for k in range(PLANES):
        light = np.ones((SIDE + 40, 40 + len(shares) * 200 - 40, 3))
        for n, share in enumerate(shares):
            t = soft(texture(n if len(set(map(str, shares))) != 3 else 0), 1.2 * abs(k - SHARP[n % 3]))
            light[20:-20, 20 + 200 * n:180 + 200 * n] += t[..., None] * np.array(share)
        clean.append(light * GROUND)
    return [c + lot.standard_normal(c.shape) * np.sqrt(GAIN * c + READ ** 2) for c in clean], clean


def tile(a, n, c):
    v = a[40:-40, 40 + 200 * n:160 + 200 * n, c]
    return v - soft(np.ascontiguousarray(v, np.float64), 3)


def share_of(a, clean, n, c):
    """The share of the sharp plane's fine detail that a holds in colour c: the slope on the sharp plane without noise. Noise cannot raise it."""
    truth = tile(clean[SHARP[n % 3]], n, c)
    return float((tile(a, n, c) * truth).sum() / (truth * truth).sum())


def named(w, n):
    """The plane that why calls sharpest at the middle, and at how many of nine places the finest size was taken from the plane that is sharp."""
    told = [why(w, x, y) for y in (60, 100, 140) for x in (60 + 200 * n, 100 + 200 * n, 140 + 200 * n)]
    return told[4].sharpest, sum(t.took[0][3] is True and t.took[0][1] == SHARP[n % 3] for t in told)


def main(to=None):
    names = 'red', 'green', 'blue'
    planes, clean = scene([(1, 0, 0), (0, 1, 0), (0, 0, 1)])
    w = stack_from(planes, white=WHITE, noise=(GAIN, READ), what='three textures, each in one colour alone, that a program drew')
    print(w, '\n')
    both = {on: fold(w, on=on).light for on in ('card', 'processor')}
    mean, master = np.mean(planes, 0), finish(w).light * WHITE
    print('detail in   sharp plane   its own plane, with noise   average of all   merge, card   merge, processor   finished   why names   finest size from the sharp plane, of 9')
    for n, c in enumerate(names):
        row = [share_of(a, clean, n, n) for a in (planes[SHARP[n]], mean, both['card'], both['processor'], master)]
        sharpest, took = named(w, n)
        print(f'{c:9} {SHARP[n]:10} ' + ' '.join(f'{v:14.3f}' for v in row) + f'   {sharpest}   {took}')
    if to:
        to = pathlib.Path(to)
        to.mkdir()
        for n, c in enumerate(names):                                   # native size: the sharp plane, the merge, the average of all planes; that colour alone, as grey
            cut = np.s_[20:-20, 20 + 200 * n:180 + 200 * n, n]
            row = np.hstack([a[cut] / GROUND[n] for a in (planes[SHARP[n]], both['card'], mean)])
            cv2.imwrite(str(to / f'{c}-alone.png'), np.uint8(np.clip((row - .55) / .9, 0, 1) ** (1 / 2.2) * 255))
    steps = 0, .05, .1, .2, .35, .5, 1
    print('\nthe same detail in green at this part of its strength: what the merge keeps of the red, of the blue')
    for part in steps:
        planes, clean = scene([(1, part, 0), (0, part, 1)] * 3, seed=int(part * 100) + 2)
        w = stack_from(planes, white=WHITE, noise=(GAIN, READ), what='textures in red and in blue with a part of them in green, that a program drew')
        a = fold(w).light
        red, blue = ([share_of(a, clean, n, c) for n in range(6) if n % 2 == c // 2] for c in (0, 2))
        low = [share_of(np.mean(planes, 0), clean, n, n % 2 * 2) for n in range(6)]
        print(f'{part:5}   red {np.mean(red):.3f} ({min(red):.3f} to {max(red):.3f})   blue {np.mean(blue):.3f} ({min(blue):.3f} to {max(blue):.3f})   the average of all planes {np.mean(low):.3f}')


if __name__ == '__main__':
    main(*sys.argv[1:2])
