"""Review of lane screen-rest, F5: a veil planted as the specification describes it.

F5 (fold.md): in the frame focused on the background, a nearer hair is a blur disc; the background beside it
carries the hair's light spread over the disc (an additive veil, S = (F M) * D_r) and loses part of the pupil
(A). Measured: within one blur radius (6.7 px) of the hairs, a veil of 5.8 % of the hairs' excess over the
background on average, 12 % of the background's own level; the master keeps half (about 6 % of level).

Plant: hair = display-linear luminance over 1.6 times its 15 px median and over 0.02; excess = luminance less
that median on hair pixels; veil = excess (per channel, the hair's colour) blurred by a 6.7 px disc, added to
non-hair pixels, scaled so that the mean added light within 6.7 px of a hair is 6 %, 12 % or 30 % of the mean
background level there. Same transform as every crop (the developed picture's sRGB values to 8 bits).

  python f5plant.py <tag> <x> <y> <s>
"""
import json
import sys

import numpy as np
import scipy.ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/review-screen/scripts')
import d3spec  # noqa: E402
from p3check import dec, enc  # noqa: E402

tag = sys.argv[1]
x, y, s = map(int, sys.argv[2:5])
a = np.asarray(d3spec.load(tag)[y:y + s, x:x + s])
lin = dec(a)
Y = lin @ np.array([0.2126, 0.7152, 0.0722])
med = ndi.median_filter(Y, 15)
hair = (Y > 1.6 * med) & (Y > 0.02)
r = 6.7
k = int(np.ceil(r))
yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
disc = (np.hypot(yy, xx) <= r).astype(float)
disc /= disc.sum()
exc = np.where(hair[..., None], np.maximum(lin - (med / np.maximum(Y, 1e-9))[..., None] * lin, 0), 0)
veil = np.stack([ndi.convolve(exc[..., c], disc, mode='nearest') for c in range(3)], -1)
near = (ndi.distance_transform_edt(~hair) <= r) & ~hair
bg = float((lin @ np.array([0.2126, 0.7152, 0.0722]))[near].mean())
vl = float((veil @ np.array([0.2126, 0.7152, 0.0722]))[near].mean())
parts, info = [a], {'tag': tag, 'x': x, 'y': y, 's': s, 'hair_px': int(hair.sum()), 'near_px': int(near.sum()),
                     'background_level_near_hairs': bg}
for share in (0.06, 0.12, 0.30):
    g = share * bg / max(vl, 1e-12)
    parts.append(enc(np.where(hair[..., None], lin, lin + g * veil)))
print(json.dumps(info))
print(d3spec.panel(f'f5-{tag}-full-x{x}-y{y}-s{s}-today-veil6-veil12-veil30', parts,
                   ['today', 'veil 6 % (claimed)', 'veil 12 % (one frame)', 'veil 30 %']))
