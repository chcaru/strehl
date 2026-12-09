"""Colour cost of the SDR gamut knee and the HDR clip (audit-finish-2026-12-08).

python colour.py <dump-dir> <out.json>
On every 3rd pixel of the shoulder output (the knee's input; finish_loss.py verified the twin):
  kneed_in_gamut: pixels the knee moves although all channels already lie in 0..1, so plain
                  sRGB could show them exactly; OKLab dE (x100) of knee vs exact, and chroma ratio
  kneed_out:      pixels outside 0..1; dE of knee+blend vs the old grey blend alone (reference only)
  hdr_negative:   BT.2020 samples below 0 in the HDR export (clipped), split by subject/ground
"""
import sys, json, pathlib
import numpy as np
from scipy import ndimage as ndi
import fa
d = pathlib.Path(sys.argv[1])
meta = json.loads((d / 'meta.json').read_text())
W, H = meta['width'], meta['height']
b = meta['baseline']; shoulder = b.get('shoulder'); limit = meta['knee_limit']
T, P_ = 0.8, 1.2
kscale = 0.0
if limit > 1.0:
    lim = min(limit, 4.0); kscale = (lim - T) / (((1 - T) / (lim - T)) ** (-P_) - 1) ** (1 / P_)

def shoulder_fn(v, k):
    m = v.max(-1); room = 1 - k
    with np.errstate(divide='ignore', invalid='ignore', over='ignore'):
        sc = np.where(m > k, (k + room * (1 - np.exp(-(m - k) / room))) / m, 1.0)
    return v * sc[..., None]

def knee(v):
    if kscale == 0.0:
        return v
    m = v.max(-1); lo = v.min(-1)
    with np.errstate(divide='ignore', invalid='ignore'):
        dd = (m - lo) / m
        x = np.maximum(dd - T, 0) / kscale
        comp = T + (dd - T) / np.power(1 + np.power(x, P_), 1 / P_)
        ratio = np.where((m > 0) & (dd > T), comp / dd, 1.0)
    return m[..., None] - (m[..., None] - v) * ratio[..., None]

def gamut_map(v):
    y = np.clip(fa.luma(v), 0, 1)[..., None]
    with np.errstate(divide='ignore', invalid='ignore'):
        neg = np.where((v < 0) & (y - v > 1e-6), -v / (y - v), 0)
        pos = np.where((v > 1) & (v - y > 1e-6), (v - 1) / (v - y), 0)
    t = np.clip(np.maximum(neg.max(-1, keepdims=True), pos.max(-1, keepdims=True)), 0, 1)
    inside = np.all((v >= 0) & (v <= 1), -1, keepdims=True)
    return np.where(inside, v, np.clip(v + (y - v) * t, 0, 1))

def oklab(rgb):
    M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    return np.cbrt(np.clip(rgb, 0, None) @ M1.T) @ M2.T

rec = np.memmap(d / 'rec.f32', dtype=np.float32, mode='r').reshape(H, W, 3)
dev = np.memmap(d / 'dev.f32', dtype=np.float32, mode='r').reshape(H, W, 3)
r = np.asarray(rec[::3, ::3], np.float32)
sh = shoulder_fn(r, shoulder) if shoulder else r
k = knee(sh)
moved = np.any(np.abs(k - sh) > 1e-6, -1)
ing = np.all((sh >= 0) & (sh <= 1), -1)
vis = fa.luma(sh) > 1 / 512
out = {'sampled_px': int(r.shape[0] * r.shape[1]), 'knee_limit': limit}
sel = moved & ing & vis
if sel.any():
    a, bb = oklab(sh[sel]), oklab(k[sel])
    de = np.linalg.norm(a - bb, axis=-1) * 100
    ca, cb_ = np.hypot(a[:, 1], a[:, 2]), np.hypot(bb[:, 1], bb[:, 2])
    out['kneed_in_gamut'] = {'frac_of_visible': float(sel.sum() / vis.sum()), 'dE_ok_p50': float(np.percentile(de, 50)),
                             'dE_ok_p95': float(np.percentile(de, 95)), 'dE_ok_max': float(de.max()),
                             'chroma_ratio_p50': float(np.median(cb_ / np.maximum(ca, 1e-9)))}
sel2 = moved & ~ing & vis
if sel2.any():
    de2 = np.linalg.norm(oklab(gamut_map(k[sel2])) - oklab(gamut_map(sh[sel2])), axis=-1) * 100
    out['kneed_out_of_gamut'] = {'frac_of_visible': float(sel2.sum() / vis.sum()), 'dE_vs_plain_blend_p50': float(np.median(de2))}
dv = np.asarray(dev[::3, ::3], np.float32) @ fa.M709_2020.T
neg = np.any(dv < 0, -1)
yl = ndi.uniform_filter(fa.luma(np.clip(np.asarray(dev[::3, ::3]), 0, None)), 5)
out['hdr_negative'] = {'frac': float(neg.mean()), 'frac_in_visible': float(np.mean(neg[yl > 0.01])),
                       'frac_in_dark': float(np.mean(neg[yl <= 0.01])),
                       'neg_depth_p99_of_luma': float(np.percentile((-dv.min(-1) / np.maximum(fa.luma(np.clip(dv, 0, None)), 1e-6))[neg & (yl > 0.01)], 99)) if (neg & (yl > 0.01)).any() else 0.0}
pathlib.Path(sys.argv[2]).write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
