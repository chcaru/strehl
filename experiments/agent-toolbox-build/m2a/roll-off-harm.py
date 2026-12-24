"""Does the fade to white make plaster of a rose mirror? One place, one master, the look's own numbers; only the fade differs.

    python -B roll-off-harm.py MASTER.tiff X Y OUT.png       (X, Y: the first pixel of 400, upright)

From pixel() of ../../agent-develop-2026-12-24/cyphogastra/code/grade.py with the numbers LACQUER of hand.py: level, shapes and
grain, the curve T, the tone, the colour gain 1.75, then the fade (L* 84 to 98, 0.75 of the way to grey) or none. Left out, for
both alike: haze, dust, rim light, dodging, the colour taken from neighbours in the dark.

It did not show the harm. On rose mirrors the colour of the lit pixels went from 0.342 to 0.333, and the two look the same; the
largest change in a scan of the whole animal was 0.691 to 0.641, on green and gold. They are pale without the fade too.
"""
import pathlib
import sys

import cv2
import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
from bench.shelf import use                                                                      # noqa: E402

T = [(0, -.6), (3, 1.8), (5, 3.7), (7, 5.45), (9, 7.0), (11, 8.55), (14, 10.55), (18, 12.5)]
TONE = [(1.5, 0), (2.6, 1.), (3.8, 5), (5.2, 17), (6.7, 38), (8.2, 58), (9.8, 75), (11.4, 86), (13, 92.5), (15, 97), (19, 99.5)]
LUMA = np.float32([.2126, .7152, .0722])


def through(points, v):
    return np.interp(v, *zip(*points))


def look(light, fade):
    level, shapes, grain = (np.asarray(a) for a in use('split', quiet=True)(light))
    base, d, t = np.log2(level * 14848 + 3), np.log2(shapes), np.log2(grain)
    k = np.clip((base - 8.5) / 2.5, 0, 1)
    k = k * k * (3 - 2 * k)
    d = np.where(d > 0, d * (1.25 * (1 - k) + 1.3 * k), d * (.45 * (1 - k) + 1.3 * k))
    lightness = through(TONE, through(T, base) + d + t * (.5 * (1 - k) + 1.3 * k))
    u = light / np.maximum(light @ LUMA, 1e-5)[..., None]
    u = 1 + (u - 1) * 1.75
    s = np.clip((lightness - 84) / 14, 0, 1)
    u = u + (1 - u) * (s * s * (3 - 2 * s) * fade)[..., None]
    y = np.where(lightness > 8, ((lightness + 16) / 116) ** 3, lightness / 903.3)[..., None]
    v = u * y                                                     # into the screen's colours, towards grey of the same light
    with np.errstate(divide='ignore', invalid='ignore'):
        room = np.where(v < y, y / (y - v), np.where(v > y, (1 - y) / (v - y), np.inf)).min(-1, keepdims=True)
    q = 1 / np.maximum(room, 1e-6)                                # soft from .7 of the way, as in the original's into()
    soft = np.where(q < .7, q, .7 + .3 * (1 - np.exp(-(q - .7) / .3))) / np.maximum(q, 1e-6)
    return np.clip(y + (v - y) * soft, 0, 1), lightness


if __name__ == '__main__':
    x, y, pad = int(sys.argv[2]), int(sys.argv[3]), 400
    master = np.rot90(tifffile.memmap(sys.argv[1], mode='r'))
    light = np.array(master[y - pad:y + 400 + pad, x - pad:x + 400 + pad], np.float32)
    cut, out = np.s_[pad:pad + 400, pad:pad + 400], []
    for fade in (0., .75):
        picture, lightness = look(light, fade)
        picture = picture[cut]
        hsv = picture.max(-1) - picture.min(-1)
        lit = lightness[cut] > 84
        print(f'fade {fade}: over L* 84: {100 * lit.mean():.1f} % of the place; colour there (largest less smallest) '
              f'{hsv[lit].mean() if lit.any() else 0:.3f}')
        out.append(np.where(picture > .0031308, 1.055 * np.maximum(picture, 1e-9) ** (1 / 2.4) - .055, picture * 12.92))
    sheet = (np.hstack([out[0], np.zeros((400, 8, 3)), out[1]]) * 255 + .5).astype(np.uint8)
    cv2.imwrite(sys.argv[4], sheet[..., ::-1])
