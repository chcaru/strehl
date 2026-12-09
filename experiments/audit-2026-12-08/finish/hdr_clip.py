"""HDR export colour: per-channel clip of negative BT.2020 samples vs a hue-keeping blend.
python hdr_clip.py <dump-dir> <out.json>
For samples of dev.f32 (every 3rd pixel) whose BT.2020 value has a negative channel: OKLab
hue change (deg) and dE x100 of the product's clip (max(c, 0)) against blending toward the
grey of equal BT.2020 luminance just far enough to reach 0 (the SDR writer's blend, in 2020).
Neither is the true colour (it lies outside Rec.2020); the number is how far the clip moves
hue relative to a hue-keeping map. Control: in-gamut samples give 0 for both.
"""
import sys, json, pathlib
import numpy as np
import fa
d = pathlib.Path(sys.argv[1]); meta = json.loads((d / 'meta.json').read_text())
W, H = meta['width'], meta['height']
dev = np.asarray(np.memmap(d / 'dev.f32', dtype=np.float32, mode='r').reshape(H, W, 3)[::3, ::3], np.float64)
v = dev @ fa.M709_2020.T
L2020 = np.array([0.2627, 0.6780, 0.0593])
neg = np.any(v < 0, -1) & (v @ L2020 > 0.002)
x = v[neg]; y = (x @ L2020)[:, None]
clip = np.maximum(x, 0)
t = np.max(np.where(x < 0, -x / (y - x), 0), -1, keepdims=True)
blend = x + (y - x) * t
Minv = np.linalg.inv(fa.M709_2020)
M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]])
ok = lambda c: np.cbrt((c @ Minv.T) @ M1.T) @ M2.T
a, b = ok(clip), ok(blend)
dh = np.degrees(np.abs(np.angle(np.exp(1j * (np.arctan2(a[:, 2], a[:, 1]) - np.arctan2(b[:, 2], b[:, 1]))))))
de = np.linalg.norm(a - b, axis=-1) * 100
dl = (a[:, 0] - b[:, 0]) * 100
out = {'neg_frac_visible': float(neg.sum() / np.sum(v @ L2020 > 0.002)), 'hue_shift_deg_p50': float(np.median(dh)),
       'hue_shift_deg_p95': float(np.percentile(dh, 95)), 'dE_ok_p50': float(np.median(de)), 'dE_ok_p95': float(np.percentile(de, 95)),
       'lightness_gain_of_clip_p50': float(np.median(dl))}
pathlib.Path(sys.argv[2]).write_text(json.dumps(out, indent=1)); print(json.dumps(out))
