"""qf-closeupp0 G: the controls of bandamp.py. python -I bandflat.py <close HDR> <published HDR> <reg json> <out txt>
Contrast in 0.3 to 0.5 cycles a pixel of 400 px of the Web-size close-up: on the back, on a lit part far out of focus
(flat: nothing there can be detail), and on the back with an extra sharpening (must raise the reading: the measure can
be fooled that way, so both sides of a pair get the same sharpening)."""
import json
import sys

import cv2
import numpy as np

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
import pairs as P  # noqa: E402

A = P.load(sys.argv[1])
H, W = A.shape[:2]
w = P.sharpen(P.resize(A, 2546, int(round(2546 * H / W))))


def amp(rgb):
    a = np.asarray(P.show(rgb)).astype(float) @ [0.2126, 0.7152, 0.0722]
    h = np.hanning(400)[:, None] * np.hanning(400)[None]
    f = np.hypot(np.fft.fftfreq(400)[:, None], np.fft.fftfreq(400)[None])
    s = np.abs(np.fft.fft2((a / a.mean() - 1) * h)) ** 2
    return np.sqrt(s[(f >= .3) & (f < .5)].mean()), a.mean()


def at(x, y):
    return P.cut(w, x * 2546 / W, y * 2546 / W)[0]


back, flat = at(3000, 5100), at(7300, 1600)
L = ['back, in focus      %.3f (mean level %.0f of 255)' % amp(back), 'lit, out of focus   %.3f (mean level %.0f of 255)' % amp(flat),
     'back, sharpened twice %.3f' % amp(P.sharpen(back))[0]]
print('\n'.join(L))
open(sys.argv[4], 'w', newline='\n').write('\n'.join(L) + '\n')
