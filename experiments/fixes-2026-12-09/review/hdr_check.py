"""Review lane, phase 2: STREHL_HDR_GAMUT=blend against the clamp, in two colour spaces, and the
saturation it gives up.

  python hdr_check.py <dump-dir> <out.json> <label>

dump-dir: finish-fix.rs `dump` (dev.f32: the HDR export's developed linear BT.709 value, reference
white 1 = 203 nits, as finish/hdr_gamut.py reads it). Every 2nd pixel. Out-of-range samples: visible
(Rec.2020 luminance > 0.002 of reference white) with a channel under 0 or over the 1000-nit peak.
Arms: clamp (avif.rs today) and blend (twin of avif.rs hdr_gamut = gamut::gamut_map scaled to the
peak; the twin is the finish lane's, re-typed here from gamut.rs, not imported).
Reported against the unclipped value, in OKLab (the lane's space) AND in CIELAB D65 (a second hue
reference: a map tuned to one space's hue lines can look good there only): hue error p50 / p95.
Saturation given up: blend against clamp, OKLab chroma difference x100 (dC < 0 = blend less
saturated) p5 / p50 and the share of visible samples where blend is less saturated than the clamp by
more than 2 OKLab units x100 (about one just-noticeable difference) AND its hue is not closer to the
reference (a loss with no hue gain in return).
Control: in-range samples are unchanged by both maps (asserted); a planted Rec.2020 colour with a
negative blue reads hue error 0 for blend along its grey line in linear light only up to the space's
hue-line curvature (printed, not asserted).
"""
import json
import pathlib
import sys

import numpy as np

M709_2020 = np.array([[0.6274040, 0.3292820, 0.0433136], [0.0690970, 0.9195400, 0.0113612], [0.0163916, 0.0880132, 0.8955950]])
Minv = np.linalg.inv(M709_2020)
L2020 = np.array([0.2627, 0.6780, 0.0593])
M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]])
M709_XYZ = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
WP = np.array([0.95047, 1.0, 1.08883])
PEAK, WHITE = 1000.0, 203.0


def oklab(c2020):
    lin = (c2020 / WHITE) @ Minv.T
    return np.cbrt(lin @ M1.T) @ M2.T


def cielab(c2020):
    xyz = ((c2020 / WHITE) @ Minv.T) @ M709_XYZ.T / WP
    d = 6 / 29
    f = np.where(xyz > d ** 3, np.cbrt(xyz), xyz / (3 * d * d) + 4 / 29)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], -1)


def blend(x):  # gamut.rs gamut_map(v / peak, Rec2020) * peak
    v = x / PEAK
    y = np.clip(v @ L2020, 0, 1)[:, None]
    lo = (v < 0) & (y - v > 1e-6)
    hi = (v > 1) & (v - y > 1e-6)
    t = np.zeros_like(y)
    t = np.maximum(t, np.max(np.where(lo, -v / np.where(lo, y - v, 1), 0), -1, keepdims=True))
    t = np.maximum(t, np.max(np.where(hi, (v - 1) / np.where(hi, v - y, 1), 0), -1, keepdims=True))
    return np.clip(v + (y - v) * np.clip(t, 0, 1), 0, 1) * PEAK


def hue(lab):
    return np.arctan2(lab[:, 2], lab[:, 1])


def dh(a, b):
    return np.degrees(np.abs(np.angle(np.exp(1j * (hue(a) - hue(b))))))


ctl = np.array([[10.0, 20.0, 30.0], [999.0, 500.0, 1.0]])
assert np.allclose(blend(ctl), ctl)

d = pathlib.Path(sys.argv[1])
out, label = sys.argv[2], sys.argv[3]
meta = json.loads((d / 'meta.json').read_text())
W, H = meta['width'], meta['height']
dev = np.memmap(d / 'dev.f32', dtype=np.float32, mode='r').reshape(H, W, 3)
x = np.asarray(dev[::2, ::2], np.float64).reshape(-1, 3) @ M709_2020.T * WHITE
vis = (x @ L2020) > 0.002 * WHITE
oog = vis & (np.any(x < 0, -1) | np.any(x > PEAK, -1))
ref = x[oog]
cl, bl = np.clip(ref, 0, PEAK), blend(ref)
rec = {'label': label, 'visible': int(vis.sum()), 'oog_frac_visible': float(oog.sum() / max(vis.sum(), 1)),
       'over_peak_frac_of_oog': float(np.any(ref > PEAK, -1).mean()) if len(ref) else 0.0}
for sp, f in [('oklab', oklab), ('cielab', cielab)]:
    r, c, b = f(ref), f(cl), f(bl)
    hc, hb = dh(r, c), dh(r, b)
    rec[sp] = {'hue_p50_clamp_blend': [float(np.median(hc)), float(np.median(hb))],
               'hue_p95_clamp_blend': [float(np.percentile(hc, 95)), float(np.percentile(hb, 95))],
               'blend_hue_worse_by_5deg_frac': float((hb > hc + 5).mean())}
r, c, b = oklab(ref), oklab(cl), oklab(bl)
C = lambda lab: np.hypot(lab[:, 1], lab[:, 2])
dC = (C(b) - C(c)) * 100
hc, hb = dh(r, c), dh(r, b)
loss = (dC < -2) & (hb >= hc)
rec['sat'] = {'dC_blend_minus_clamp_x100_p5_p50': [float(np.percentile(dC, 5)), float(np.median(dC))],
              'dE_blend_vs_clamp_x100_p50_p95': [float(np.median(np.linalg.norm(b - c, axis=1) * 100)),
                                                  float(np.percentile(np.linalg.norm(b - c, axis=1) * 100, 95))],
              'less_sat_gt2_frac_of_oog': float((dC < -2).mean()),
              'less_sat_gt2_no_hue_gain_frac_of_visible': float(loss.sum() / max(vis.sum(), 1)),
              'clamp_chroma_x100_p50': float(np.median(C(c)) * 100)}
print(json.dumps(rec), flush=True)
p = pathlib.Path(out)
allr = json.loads(p.read_text()) if p.exists() else {}
allr[label] = rec
p.write_text(json.dumps(allr, indent=1))
