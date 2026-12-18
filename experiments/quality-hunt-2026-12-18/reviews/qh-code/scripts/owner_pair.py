"""Owner-ready pair for qh-code-01: the Web preset today against the same preset with its threshold at 0.009,
both made by the product's export path (`qhr_web_renditions`), at the Web size.

    python -I owner_pair.py <buffer dir> <arm a> <arm b> <x> <y> <s> <out png>

One display transform for both panels: nits / 203 (reference white -> 1.0), Rec.2020 to linear sRGB,
clipped to 0..1, sRGB-coded, 8 bit. Panels side by side with a 4 px grey gutter.
"""
import pathlib
import sys

import imagecodecs
import numpy as np

src = pathlib.Path(sys.argv[1])
a_name, b_name = sys.argv[2], sys.argv[3]
x, y, s = map(int, sys.argv[4:7])
M = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])


def load(name):
    f = next(src.glob(name + '-2546x*.f32'))
    w, h = map(int, f.stem.split('-')[-1].split('x'))
    return np.fromfile(f, '<f4').reshape(h, w, 3).astype(np.float64)[y:y + s, x:x + s]


def view(n):
    v = np.clip((n / 203.0) @ M.T, 0, 1)
    return (np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055) * 255 + 0.5).astype(np.uint8)


a, b = view(load(a_name)), view(load(b_name))
gut = np.full((s, 4, 3), 128, np.uint8)
imagecodecs.imwrite(sys.argv[7], np.concatenate([a, gut, b], 1))
print('written', sys.argv[7])
