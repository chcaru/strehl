"""Review, D6: numbers from the headless Edge screenshots.

For each two-panel screenshot: mean display-linear luminance of the HDR panel over the SDR panel, share of pixels
with a channel at 255, median OKLab chroma of lit pixels. Control: the SDR panel of each native crop against the
SDR AVIF decoded by libavif (imagecodecs), the same window (max abs difference in 8-bit codes); and the forced
colour-profile shots against the default ones.
"""
import json
import pathlib
import re
import sys

import imagecodecs
import numpy as np
from PIL import Image

S = pathlib.Path('C:/strehl-scratch/impl/review-screen2')
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/review-screen/experiments/frontier-impl-2026-12-10/reviews/screen-rest/scripts')
import d3spec  # noqa: E402

W = np.array([0.2126, 0.7152, 0.0722])


def stats(a):
    lin = d3spec.dec(a / 255.0)
    Y = lin @ W
    lab = d3spec.oklab(lin)
    lit = Y > 0.01
    return {'mean_lum': float(Y.mean()), 'at_255_pct': float(100 * (a == 255).any(-1).mean()),
            'chroma_med_lit': float(np.median(np.hypot(lab[..., 1], lab[..., 2])[lit])) if lit.any() else None,
            'lit_pct': float(100 * lit.mean())}


dec = {}
res = []
for png in sorted((S / 'shots').glob('*.png')):
    a = np.asarray(Image.open(png).convert('RGB')).astype(np.float64)
    r = {'shot': png.name}
    m = re.match(r'(harl|moth|scarab)-x(\d+)-y(\d+)-s400', png.name)
    ov = re.match(r'(harl|moth|scarab)-overview-600', png.name)
    if m or ov:
        w = 400 if m else 600
        left, right = a[:, :w], a[:, w + 6:2 * w + 6]
        if ov:
            h = int(np.argmax((a[:, :600] == 90).all(-1).all(-1))) or a.shape[0]
            left, right = left[:h], right[:h]
        sl, sr = stats(left), stats(right)
        r.update({'sdr': sl, 'hdr_web': sr, 'light_hdr_over_sdr': sr['mean_lum'] / max(sl['mean_lum'], 1e-12)})
        if m and 'forced' not in png.name:
            t, x, y = m.group(1), int(m.group(2)), int(m.group(3))
            if t not in dec:
                dec[t] = imagecodecs.avif_decode((S / 'files' / t / 'sdr.avif').read_bytes())
            d = dec[t]
            ref = d[y:y + 400, x:x + 400].astype(np.float64)
            if d.dtype != np.uint8:
                bits = 10 if d.max() <= 1023 else (12 if d.max() <= 4095 else 16)
                ref = np.round(ref * 255.0 / (2 ** bits - 1))
            r['sdr_decode_dtype'] = str(d.dtype)
            r['control_sdr_panel_vs_libavif_max_abs_codes'] = float(np.abs(left - ref).max())
            r['control_sdr_panel_vs_libavif_mean_abs_codes'] = float(np.abs(left - ref).mean())
    else:
        r['whole'] = stats(a)
    res.append(r)
for base in ('harl-x6800-y3000-s400-sdr-vs-hdrweb', 'harl-overview-600-sdr-vs-hdrweb'):
    a = np.asarray(Image.open(S / 'shots' / f'{base}.png')).astype(int)
    for k in ('forced-srgb', 'forced-hdr10'):
        b = np.asarray(Image.open(S / 'shots' / f'{base}-{k}.png')).astype(int)
        res.append({'control': f'{base} default vs {k}', 'max_abs_codes': int(np.abs(a - b).max()),
                    'mean_abs_codes': float(np.abs(a - b).mean())})
print(json.dumps(res, indent=1))
(S / 'measure.json').write_text(json.dumps(res, indent=1))
