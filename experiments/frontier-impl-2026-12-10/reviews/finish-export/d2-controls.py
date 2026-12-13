"""D2 (review of lane finish-export): can an existing control grade the glint cores today?

  python d2-controls.py <d2out-dir> <crop-dir> <out.json>

<d2out-dir>/<arm>-<e0|ep|em>/crop.png: the product's full-resolution export (16-bit sRGB PNG) of the
green scarab's glint field, source window x 5800..6580, y 2800..3580 of the 9504 x 6336 master, with
the owner's recipe and one existing control changed: `owner` (as saved), `glints025` and `glints0`
(the Glints slider at 0.25 and 0), `hlwh-100` (Highlights and Whites at -100), `exp-2` (Exposure -2).
`ep` and `em` are the same at +1/8 and -1/8 stop more exposure.

Glint cores: pixels whose largest channel is at 0.99 or more in `owner` at e0 (the flat shoulder).
Per arm: the share of those still flat, the share white (all channels 0.98 or more), their codes per
stop (8-bit coded luma, (ep - em) / 0.25), and the mean change of coded luma against `owner` on the
rest of the subject (coded luma over 0.02) in 8-bit codes. The 380 px crops at the lane's D2 place
(x 6000, y 3000) are written for each arm, the codes as written (one display transform).
"""
import json
import pathlib
import sys

import cv2
import numpy as np

root, crops, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
crops.mkdir(parents=True, exist_ok=True)


def load(arm, e):
    a = cv2.imread(str(root / f'{arm}-{e}' / 'crop.png'), cv2.IMREAD_UNCHANGED)
    return a[..., ::-1].astype(np.float64) / 65535.0


def luma8(c):
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    e = np.where(y <= 0.0031308, y * 12.92, 1.055 * np.power(np.clip(y, 0, 1), 1 / 2.4) - 0.055)
    return e * 255


owner = load('owner', 'e0')
core = owner.max(axis=-1) >= 0.99
rest = (luma8(owner) > 0.02 * 255) & ~core
res = {'core_pixels': int(core.sum()), 'rest_pixels': int(rest.sum())}
for arm in ('owner', 'glints025', 'glints0', 'hlwh-100', 'exp-2'):
    e0, ep, em = load(arm, 'e0'), load(arm, 'ep'), load(arm, 'em')
    slope = (luma8(ep) - luma8(em)) / 0.25
    res[arm] = {
        'core_still_flat': round(float((e0.max(axis=-1)[core] >= 0.99).mean()), 4),
        'core_white': round(float((e0.min(axis=-1)[core] >= 0.98).mean()), 4),
        'core_codes_per_stop': round(float(np.median(slope[core])), 3),
        'core_mean_luma8': round(float(luma8(e0)[core].mean()), 2),
        'rest_mean_change8': round(float((luma8(e0) - luma8(owner))[rest].mean()), 3),
        'rest_mean_abs_change8': round(float(np.abs(luma8(e0) - luma8(owner))[rest].mean()), 3),
    }
    c = np.round(e0[200:580, 200:580] * 255).astype(np.uint8)
    cv2.imwrite(str(crops / f'd2-existing-scarab-x6000-y3000-s380-{arm}-e0.png'), c[..., ::-1])
    print(arm, res[arm])
out.write_text(json.dumps(res, indent=1))
