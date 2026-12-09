"""Finish-stage loss budget for one developed master (audit-finish-2026-12-08).

python finish_loss.py <dump-dir> <master.tiff> <out.json>

Inputs: the dump written by finish-audit.rs (rec/dev/disp/disp8) and the master it read.
Stages, every one compared on coded luma Y' = 0.2126 R' + 0.7152 G' + 0.0722 B' (sRGB code
for the SDR view, PQ code for HDR):
  R0  plain placement: sRGB code of (Y - black) / (white - black), the neutral reference
  P   the baseline's placement (soft toe at black)
  Rc  + the recipe (global tone/colour, adaptive spatial curves, neighbourhood stage)
  D   + shoulder, gamut knee, gamut blend, sRGB code, display contrast (float)
  D8  the desktop's 8-bit codes
  H   HDR export value: dev * 203 nits in BT.2020, clipped to 0..1000 nits, PQ code (float)
  H10 the same through 10-bit full-range 4:4:4 Y'CbCr rounding (the AV1 encoder's input)
A python twin of D is verified against the product's disp.f32 before any ablation.
"""
import sys, json, pathlib
import numpy as np
import tifffile
from scipy import ndimage as ndi
import fa

d, master_path, out_path = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
meta = json.loads((d / 'meta.json').read_text())
W, H = meta['width'], meta['height']
b = meta['baseline']
black, white, contrast = b['black'], b['white'], b['contrast']
shoulder = b.get('shoulder')
egain = b['exposure_gain']
limit = meta['knee_limit']

def mm(name, dt=np.float32):
    return np.memmap(d / name, dtype=dt, mode='r').reshape(H, W, 3)
rec, dev, disp, disp8 = mm('rec.f32'), mm('dev.f32'), mm('disp.f32'), mm('disp8.u8', np.uint8)
master = tifffile.memmap(master_path) if True else None

def place(v):
    l = np.maximum(fa.luma(v), 0)
    s = 1.0 / (white - black)
    y = (l - black) * s
    soft = 0.5 * (y + np.sqrt(y * y + 0.004 ** 2))
    with np.errstate(divide='ignore', invalid='ignore'):
        g = np.where(l > 0, np.minimum(soft / l, s) * egain, 0)
    return v * g[..., None]

def shoulder_fn(v, k):
    m = v.max(-1)
    room = 1 - k
    rolled = k + room * (1 - np.exp(-(m - k) / room))
    with np.errstate(divide='ignore', invalid='ignore'):
        sc = np.where(m > k, rolled / m, 1.0)
    return v * sc[..., None]

T, P_ = 0.8, 1.2
if limit > 1.0:
    lim = min(limit, 4.0)
    kscale = (lim - T) / (((1 - T) / (lim - T)) ** (-P_) - 1) ** (1 / P_)
else:
    kscale = 0.0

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
    t = np.zeros(v.shape[:-1] + (1,), np.float32)
    with np.errstate(divide='ignore', invalid='ignore'):
        neg = np.where((v < 0) & (y - v > 1e-6), -v / (y - v), 0)
        pos = np.where((v > 1) & (v - y > 1e-6), (v - 1) / (v - y), 0)
    t = np.clip(np.maximum(neg.max(-1, keepdims=True), pos.max(-1, keepdims=True)), 0, 1)
    inside = np.all((v >= 0) & (v <= 1), -1, keepdims=True)
    return np.where(inside, v, np.clip(v + (y - v) * t, 0, 1))

def style(x):
    return x + (x * x * (3 - 2 * x) - x) * contrast

def chain(r, use_shoulder=True, hue_keep=False):
    v = shoulder_fn(r, shoulder) if (shoulder and use_shoulder) else r
    v = gamut_map(knee(v))
    e = fa.srgb_encode(v)
    if not hue_keep:
        return style(e)
    # alternative: the same contrast curve on coded luma, one gain for all channels
    yl = fa.luma(v)
    ye = fa.srgb_encode(yl)
    with np.errstate(divide='ignore', invalid='ignore'):
        g = np.where(ye > 0, fa.srgb_decode(style(ye)) / np.maximum(yl, 1e-12), 0)
    return fa.srgb_encode(np.clip(v * g[..., None], 0, 1))

L = {k: np.empty((H, W), np.float32) for k in ['R0', 'P', 'Rc', 'D', 'D8', 'Dns', 'Dhue', 'H', 'H10']}
twin_err = 0.0; twin_err_p = []
q8_check = 0
over_1000 = 0; under_0 = 0; sub_px = 0
kneed = 0; gamut_out = 0
S = 256
for y0 in range(0, H, S):
    y1 = min(H, y0 + S)
    m = np.asarray(master[y0:y1], np.float32)
    r = np.asarray(rec[y0:y1]); dv = np.asarray(dev[y0:y1]); ds = np.asarray(disp[y0:y1]); d8 = np.asarray(disp8[y0:y1])
    yl = (fa.luma(m) - black) / (white - black)
    L['R0'][y0:y1] = fa.srgb_encode(yl)
    L['P'][y0:y1] = fa.luma(fa.srgb_encode(place(m)))
    L['Rc'][y0:y1] = fa.luma(fa.srgb_encode(r))
    tw = chain(r)
    e = np.abs(tw - ds)
    twin_err = max(twin_err, float(e.max()))
    twin_err_p.append(float(np.percentile(e, 99.99)))
    q8_check += int(np.count_nonzero((ds * 255 + 0.5).astype(np.uint8) != d8))
    L['D'][y0:y1] = fa.luma(ds)
    L['D8'][y0:y1] = fa.luma(d8.astype(np.float32) / 255)
    L['Dns'][y0:y1] = fa.luma(chain(r, use_shoulder=False))
    L['Dhue'][y0:y1] = fa.luma(chain(r, hue_keep=True))
    sh = shoulder_fn(r, shoulder) if shoulder else r
    kneed += int(np.count_nonzero(np.any(np.abs(knee(sh) - sh) > 1e-6, -1)))
    gamut_out += int(np.count_nonzero(np.any((knee(sh) < 0) | (knee(sh) > 1), -1)))
    nits = (dv @ fa.M709_2020.T) * 203.0
    over_1000 += int(np.count_nonzero(np.any(nits > 1000, -1)))
    under_0 += int(np.count_nonzero(np.any(nits < 0, -1)))
    pq = fa.pq_encode(np.clip(nits, 0, 1000))
    kr, kb = 0.2627, 0.0593
    Y = kr * pq[..., 0] + (1 - kr - kb) * pq[..., 1] + kb * pq[..., 2]
    L['H'][y0:y1] = Y
    Yq = np.clip(np.round(Y * 1023), 0, 1023) / 1023
    cb = np.clip(np.round((pq[..., 2] - Y) / (2 * (1 - kb)) * 1023) + 512, 0, 1023)
    cr = np.clip(np.round((pq[..., 0] - Y) / (2 * (1 - kr)) * 1023) + 512, 0, 1023)
    L['H10'][y0:y1] = Yq  # luma code after rounding; chroma rounding reported separately
res = {'dump': str(d), 'master': master_path, 'baseline': b, 'knee_limit': limit,
       'twin_max_abs_err': twin_err, 'twin_p9999_err_max': max(twin_err_p), 'disp8_mismatch_px': q8_check,
       'pixels': W * H, 'kneed_px': kneed, 'gamut_blend_px': gamut_out,
       'hdr_over_1000nits_px': over_1000, 'hdr_negative_px': under_0}

# masks
ysm = ndi.uniform_filter(L['R0'], 9)
subject = ysm > 0.10
subject = ndi.binary_opening(subject, iterations=2)
dist = ndi.distance_transform_edt(~subject).astype(np.float32)
ground = (dist > 48) & (ndi.uniform_filter(L['R0'], 31) < 0.06)
inner = ndi.binary_erosion(subject, iterations=6)
res['subject_frac'] = float(subject.mean()); res['ground_frac'] = float(ground.mean())
tone = ndi.gaussian_filter(L['R0'], 4)
bins = {'shadow': inner & (tone < 0.25), 'mid': inner & (tone >= 0.25) & (tone < 0.7), 'high': inner & (tone >= 0.7)}
res['tone_bin_frac'] = {k: float(v.mean()) for k, v in bins.items()}

BANDS = {}
def band_of(k):
    if k not in BANDS:
        BANDS[k] = fa.bands(L[k])
    return BANDS[k]

def tr(a, bb, mask):
    rows = []
    for ba, bb_ in zip(band_of(a), band_of(bb)):
        x, y = ba[mask].astype(np.float64), bb_[mask].astype(np.float64)
        aa = float(np.sum(x * x)); g = float(np.sum(x * y)) / aa
        rows.append({'gain': round(g, 4), 'nsr': round(float(np.sum((y - g * x) ** 2)) / aa, 5),
                     'rms_in': round((aa / x.size) ** 0.5, 5)})
    return rows
steps = [('R0', 'P', 'placement toe'), ('P', 'Rc', 'recipe (tone, colour, adaptive, neighbourhood)'),
         ('Rc', 'D', 'shoulder+knee+gamut+display contrast'), ('D', 'D8', '8-bit display codes'),
         ('R0', 'D8', 'total to desktop view'), ('Rc', 'Dns', 'display chain without shoulder'),
         ('H', 'H10', '10-bit PQ rounding'), ('R0', 'H', 'total to HDR export value (PQ domain vs sRGB R0)')]
res['transfer'] = {}
for a, bb, label in steps:
    res['transfer'][f'{a}->{bb}'] = {'label': label, **{k: tr(a, bb, msk) for k, msk in bins.items()}}

# colour: the per-channel display contrast against one luma gain (the same curve)
ds_l = L['D']; dh_l = L['Dhue']
res['display_contrast_hue_alt_luma_diff_p50_p99'] = [float(np.percentile(np.abs(ds_l - dh_l)[inner], q)) for q in (50, 99)]

# ground
g8 = disp8[::1][ground] if False else None
gm = ground
codes = np.asarray(disp8).max(-1)
gc = codes[gm]
res['ground'] = {'px': int(gm.sum()), 'frac_zero': float(np.mean(gc == 0)), 'mean_code': float(gc.mean()),
                 'p99_code': float(np.percentile(gc, 99)), 'p999_code': float(np.percentile(gc, 99.9)),
                 'max_code': int(gc.max()),
                 'hist_0_8': [int(np.sum(gc == k)) for k in range(9)]}
# self-dither: float noise of the ground in 8-bit code units (high-pass, sigma 1 residual)
Df = L['D'] * 255
hp = Df - ndi.gaussian_filter(Df, 1.5)
res['ground']['float_noise_codes_rms'] = float(np.sqrt(np.mean(hp[gm] ** 2)))
# nonzero plateau runs along rows (long runs of one nonzero code = visible bands)
runs = []
c = codes
for yy in range(0, H, 16):
    row = c[yy]; gr = gm[yy]
    v = np.where(gr & (row > 0), row.astype(np.int32), -1)
    change = np.flatnonzero(np.diff(v) != 0) + 1
    starts = np.r_[0, change]; ends = np.r_[change, len(v)]
    for s0, e0 in zip(starts, ends):
        if v[s0] > 0:
            runs.append(e0 - s0)
runs = np.array(runs) if runs else np.array([0])
res['ground']['nonzero_run_mean_px'] = float(runs.mean()); res['ground']['nonzero_run_p99_px'] = float(np.percentile(runs, 99))
res['ground']['nonzero_runs_ge_32px'] = int(np.sum(runs >= 32))

# halo profile: mean coded luma of near-ground pixels by distance from the subject edge,
# on the neutral reference and on the desktop view (dark surroundings only)
dark_near = ndi.uniform_filter(L['R0'], 31) < 0.12
prof = []
for lo, hi in [(1, 4), (4, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 256)]:
    ring = (dist >= lo) & (dist < hi) & dark_near
    if ring.sum() == 0:
        continue
    prof.append({'ring_px': [lo, hi], 'n': int(ring.sum()), 'R0': float(L['R0'][ring].mean() * 255),
                 'D8': float(L['D8'][ring].mean() * 255), 'D8_zero_frac': float(np.mean(codes[ring] == 0))})
res['edge_ring_profile_codes'] = prof
pathlib.Path(out_path).write_text(json.dumps(res, indent=1))
np.save(pathlib.Path(out_path).with_suffix('.masks.npy'), np.stack([subject, ground]).astype(np.uint8)[:, ::4, ::4])
print(json.dumps({k: res[k] for k in ['twin_max_abs_err', 'disp8_mismatch_px', 'kneed_px', 'hdr_over_1000nits_px', 'ground']}, indent=1))
