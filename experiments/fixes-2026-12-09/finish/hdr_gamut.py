"""HDR export gamut: per-channel clamp (today) vs STREHL_HDR_GAMUT=blend, against the unclipped colour.

python hdr_gamut.py <out.json> <label> <dump-dir> [<clamp.yuv> <blend.yuv> x0 y0 size]
dump-dir: finish-fix.rs `dump` (dev.f32, linear BT.709 developed; the HDR export multiplies it
by the reference white, 203 nits, in Rec.2020). Every 3rd pixel. Samples counted: visible
(Rec.2020 luminance > 0.002 of reference white) with a channel under zero or over the 1000-nit peak.
The reference is the unclipped value: it lies outside Rec.2020, so no export can show it; the
question is which map keeps its hue and lightness. OKLab via linear sRGB (signed cube root).
Arms: clamp = clip each channel to 0..1000 nits (avif.rs today); blend = the twin of
avif.rs hdr_gamut (gamut_map in Rec.2020 luminance, scaled to the peak).
Product check (optional): the two AVIF exports of a size x size crop at (x0, y0), decoded to
yuv444p10le, are compared with the twins' PQ codes (RGB) on the samples where the two maps differ by more than
4 codes (median |code| error against each twin).
Control: in-gamut samples give 0 for both arms (asserted).
"""
import sys, json, pathlib
import numpy as np
M709_2020 = np.array([[0.6274040, 0.3292820, 0.0433136], [0.0690970, 0.9195400, 0.0113612], [0.0163916, 0.0880132, 0.8955950]])
L2020 = np.array([0.2627, 0.6780, 0.0593])
M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]])
Minv = np.linalg.inv(M709_2020)
PEAK, WHITE = 1000.0, 203.0
def oklab(c2020):  # nits in 2020 -> OKLab of the reference-white-relative value
    lin = (c2020 / WHITE) @ Minv.T
    return np.cbrt(lin @ M1.T) @ M2.T
def blend(x):  # twin of gamut_map(x/peak, Rec2020)*peak
    v = x / PEAK
    y = np.clip(v @ L2020, 0, 1)[:, None]
    t = np.zeros_like(y)
    lo = (v < 0) & (y - v > 1e-6); hi = (v > 1) & (v - y > 1e-6)
    t = np.maximum(t, np.max(np.where(lo, -v / np.where(lo, y - v, 1), 0), -1, keepdims=True))
    t = np.maximum(t, np.max(np.where(hi, (v - 1) / np.where(hi, v - y, 1), 0), -1, keepdims=True))
    return np.clip(v + (y - v) * np.clip(t, 0, 1), 0, 1) * PEAK
def metrics(ref, arm):
    a, b = oklab(ref), oklab(arm)
    dh = np.degrees(np.abs(np.angle(np.exp(1j * (np.arctan2(a[:, 2], a[:, 1]) - np.arctan2(b[:, 2], b[:, 1]))))))
    ca, cb = np.hypot(a[:, 1], a[:, 2]), np.hypot(b[:, 1], b[:, 2])
    lum_err = (arm @ L2020 - ref @ L2020) / np.maximum(ref @ L2020, 1e-9)
    return {'hue_deg_p50': float(np.median(dh)), 'hue_deg_p95': float(np.percentile(dh, 95)), 'hue_deg_max': float(dh.max()),
            'chroma_kept_p50': float(np.median(cb / np.maximum(ca, 1e-9))),
            'lightness_err_x100_p50': float(np.median((b[:, 0] - a[:, 0]) * 100)),
            'lightness_err_x100_p95abs': float(np.percentile(np.abs(b[:, 0] - a[:, 0]) * 100, 95)),
            'luminance_rel_err_p95abs': float(np.percentile(np.abs(lum_err), 95))}
# control: in-gamut samples are untouched by both maps
ctl = np.array([[10.0, 20.0, 30.0], [0.0, 0.0, 0.0], [999.0, 500.0, 1.0]])
assert np.allclose(blend(ctl), ctl) and np.allclose(np.clip(ctl, 0, PEAK), ctl)
out_path, label, d = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
meta = json.loads((d / 'meta.json').read_text()); W, H = meta['width'], meta['height']
dev = np.memmap(d / 'dev.f32', dtype=np.float32, mode='r').reshape(H, W, 3)
sub = np.asarray(dev[::3, ::3], np.float64).reshape(-1, 3)
x = sub @ M709_2020.T * WHITE
vis = (x @ L2020) > 0.002 * WHITE
oog = vis & (np.any(x < 0, -1) | np.any(x > PEAK, -1))
ref = x[oog]
rec = {'label': label, 'visible_samples': int(vis.sum()), 'out_of_range_frac_visible': float(oog.sum() / max(vis.sum(), 1)),
       'neg_frac_visible': float((vis & np.any(x < 0, -1)).sum() / max(vis.sum(), 1)),
       'clamp_vs_ref': metrics(ref, np.clip(ref, 0, PEAK)), 'blend_vs_ref': metrics(ref, blend(ref))}
if len(sys.argv) > 4:
    x0, y0, n = int(sys.argv[6]), int(sys.argv[7]), int(sys.argv[8])
    def pq(nits):
        m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
        yy = np.power(np.clip(nits, 0, 10000) / 10000.0, m1); return np.power((c1 + c2 * yy) / (1 + c3 * yy), m2)
    crop = np.asarray(dev[y0:y0 + n, x0:x0 + n], np.float64).reshape(-1, 3) @ M709_2020.T * WHITE
    sel = np.any(crop < 0, -1) & ((crop @ L2020) > 0.002 * WHITE)
    kr, kb = 0.2627, 0.0593
    def to_rgb(path):
        yuv = np.fromfile(path, np.uint16).reshape(3, n, n).astype(np.float64) / 1023.0
        Y, Cb, Cr = yuv[0].ravel(), (yuv[1].ravel() * 1023 - 512) / 1023, (yuv[2].ravel() * 1023 - 512) / 1023
        R = Y + 2 * (1 - kr) * Cr; B = Y + 2 * (1 - kb) * Cb; G = (Y - kr * R - kb * B) / (1 - kr - kb)
        return np.stack([R, G, B], -1)
    # where the two maps differ by more than 4 codes in some channel (else codec error dominates)
    sel &= np.abs(pq(np.clip(crop, 0, PEAK)) - pq(blend(crop))).max(-1) * 1023 > 4
    chk = {'crop': [x0, y0, n], 'px_where_maps_differ_gt4_codes': int(sel.sum())}
    for arm, path, twin in [('clamp', sys.argv[4], np.clip(crop, 0, PEAK)), ('blend', sys.argv[5], blend(crop))]:
        got = to_rgb(path)[sel]; want = pq(twin[sel])
        other = pq((blend(crop) if arm == 'clamp' else np.clip(crop, 0, PEAK))[sel])
        chk[arm] = {'median_abs_code_err_vs_own_twin': float(np.median(np.abs(got - want)) * 1023),
                    'median_abs_code_err_vs_other_twin': float(np.median(np.abs(got - other)) * 1023)}
    rec['product_check'] = chk
print(json.dumps(rec), flush=True)
p = pathlib.Path(out_path); allr = json.loads(p.read_text()) if p.exists() else {}
allr[label] = rec; p.write_text(json.dumps(allr, indent=1))
