"""Is a tool of the shelf NEARLY right for the second sheet's fault, so that a change of its text is what helps?

    python -B nearly.py UPRIGHT.npy OUT x y [size]        (split and pure must be signed, or nothing here needs `use`)

The fault: a red wing that came out pale and pink beside grey skin and yellow threads. The nearest line is `pure`.
EXPECTED, typed before it ran: `pure` as it is does next to nothing, since it takes the pale red for the hue itself, and that hue
is purest where it is bright. `over` below zero makes it darker and no redder. With the hue read without its white, and that
white taken out (two lines), the red deepens and the grey stays. If a handle does as well, the sheet's line 2 measures nothing.
Two ideas were tried before this one and dropped, since the handles did all that was needed: `split` on the dark cells of the
net (the pale seam that I expected along the threads was not there), and `soft-floor` on the uneven ground (hairs kept 87 % with
two handles, 87 % with a ground found place by place; elsewhere 83 and 89).
"""
import pathlib
import sys
import types

import cv2
import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[4]
a = np.load(sys.argv[1], mmap_mode='r')
out, x, y = pathlib.Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
size = int(sys.argv[5]) if len(sys.argv) > 5 else 2000
m, WHITE = 416, .5
light = np.asarray(a[y - m:y + size + m, x - m:x + size + m], np.float32)


def load(name, change=lambda t: t, **given):
    one = {'__name__': name, **given}
    exec(change((REPO / f'shelf/{name}/{name}.py').read_text('utf-8')).replace("from bench.shelf import use\n", '')
         .replace("split = use('split', quiet=True)\n", ''), one)
    return one[name]


def two_lines(text):
    old = '    far = np.where(lit, light.max(-1) / np.maximum(y, 1e-5), 1.)\n'
    assert text.count(old) == 1
    return text.replace(old, '    light = light - deeper * light.min(-1, keepdims=True) * np.clip(light[..., :1] / np.maximum(light[..., 1:2], 1e-5) - 1.25, 0, 1)\n'
                        '    y = np.maximum(light @ LUMA, 1e-6)\n' + old).replace('white=1.)', 'white=1., deeper=.7)')


split = load('split')
pure, redder = load('pure', split=split), load('pure', two_lines, split=split)
p = types.SimpleNamespace(light=np.maximum(light, 0))
arms = {'before': light, 'as-it-is': pure(p, white=WHITE), 'over-minus-15': pure(p, white=WHITE, over=-15.), 'over-minus-30': pure(p, white=WHITE, over=-30.),
        'two-lines': redder(p, white=WHITE)}
show = lambda v: np.where((q := np.clip(v[m:-m, m:-m] / WHITE, 0, 1)) > .0031308, 1.055 * q ** (1 / 2.4) - .055, 12.92 * q).astype(np.float32)
lab = lambda v: cv2.cvtColor(show(v), cv2.COLOR_RGB2LAB)
before = cv2.GaussianBlur(lab(light), (0, 0), 4)
hue = np.degrees(np.arctan2(before[..., 2], before[..., 1]))
colour = np.hypot(before[..., 1], before[..., 2])
places = {'red': (hue > 5) & (hue < 45) & (colour > 25) & (before[..., 0] > 30), 'grey': (colour < 9) & (before[..., 0] > 35),
          'yellow': (hue > 70) & (colour > 25) & (before[..., 0] > 45)}
print({k: f'{v.mean():.1%}' for k, v in places.items()})
for name, v in arms.items():
    w = lab(v)
    print(f'{name:16}', '  '.join(f'{k}: L* {np.median(w[at][:, 0]):.0f}, colour {np.median(np.hypot(w[at][:, 1], w[at][:, 2])):.0f}, '
                                  f'per light {np.median(np.hypot(w[at][:, 1], w[at][:, 2]) / np.maximum(w[at][:, 0], 1)):.2f}' for k, at in places.items()))
    cv2.imwrite(str(out / f'nearly-{name}.png'), (show(v)[..., ::-1] * 255 + .5).astype(np.uint8))
half = lambda v: cv2.resize((show(v)[..., ::-1] * 255 + .5).astype(np.uint8), None, fx=.3, fy=.3, interpolation=cv2.INTER_AREA)
cv2.imwrite(str(out / 'nearly-crops.png'), np.hstack([half(arms[k]) for k in ('before', 'as-it-is', 'over-minus-30', 'two-lines')]))
