"""qf-veilseam: native crops of the eye edge, the model's arms beside today's renders, one display transform.

    python -I crops.py <out dir>

Crop: master x 560..944, y 3960..4344 (384 px), no resampling. Display transform for every panel (the round's for
this picture): (v - 0.00025) / (1.1539 - 0.00025), clipped, then the sRGB curve; luma (BT.709) only, so grey.
Panels: today (Coff), window (Cwin), the model's target (hard composite of P41to52 and P10to20), the model in the
engine's form (plane grid, 7 bands, today's operators), the seam rule (side-restricted from level 2), the rule
with its mask 16 px into the bright side. The model panels are the hard composite plus the plane-grid difference
repeated 2 x 2, as seam_real2.py reads them. A second set with a brighter transform (white 0.08) shows the eye.
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

D = 'C:/strehl-scratch/impl/qf-veilseam/data'
Y0F = 2900
X0, Y0, SZ = 560, 3960, 384
E = np.load(D + '/eye.npy').astype(np.float64)
B = np.load(D + '/bright.npy').astype(np.float64)
today = np.load(D + '/today.npy').astype(np.float64)
win = np.load(D + '/win.npy').astype(np.float64)
ev = np.arange(4060, 4321) - Y0F
e_rows = S.row_edges(E, ev, 711, 791)


def mask_from(shift=0):
    e = e_rows + shift
    eo = np.empty(E.shape[0], np.int64)
    eo[:ev[0]] = e[0]
    eo[ev[0]:ev[-1] + 1] = e
    eo[ev[-1] + 1:] = e[-1]
    return (np.arange(E.shape[1])[None, :] >= eo[:, None]).astype(np.int8)


side = mask_from()
H = np.where(side == 1, B, E)
Ep = E.reshape(E.shape[0] // 2, 2, E.shape[1] // 2, 2).mean(axis=(1, 3))
Bp = B.reshape(B.shape[0] // 2, 2, B.shape[1] // 2, 2).mean(axis=(1, 3))
Hp = np.where(side[::2, ::2] == 1, Bp, Ep)
true_sides = S.side_levels(side[::2, ::2], 7)


def arm(rule_side=None, K=None):
    sides = S.side_levels(rule_side[::2, ::2], 7) if rule_side is not None else None
    pe = S.build(Ep, 7, 'eng', sides, K)
    pb = S.build(Bp, 7, 'eng', sides, K)
    lap = [np.where(true_sides[k] == 1, pb[k], pe[k]) for k in range(8)]
    Op = S.collapse(lap, 'eng', sides, K)
    return H + np.repeat(np.repeat(Op - Hp, 2, 0), 2, 1)


panels = [('today-Coff', today), ('window-Cwin', win), ('model-target-hard', H), ('model-engine-form-n7', arm()),
          ('rule-side-K2', arm(side, 2)), ('rule-side-K2-mask-plus16', arm(mask_from(16), 2))]


def show(a, white):
    v = np.clip((a - 0.00025) / (white - 0.00025), 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


out = sys.argv[1]
os.makedirs(out, exist_ok=True)
for white, tag in ((1.1539, 'owner'), (0.08, 'bright')):
    strip = []
    for name, a in panels:
        c = a[Y0 - Y0F:Y0 - Y0F + SZ, X0:X0 + SZ]
        img = show(c, white)
        Image.fromarray(img).save('%s/%s-%s-x%d-y%d-%dpx.png' % (out, name, tag, X0, Y0, SZ))
        strip.append(img)
        strip.append(np.full((SZ, 4), 255, np.uint8))
    Image.fromarray(np.hstack(strip[:-1])).save('%s/strip-%s-x%d-y%d-%dpx.png' % (out, tag, X0, Y0, SZ))
print('written', out)
