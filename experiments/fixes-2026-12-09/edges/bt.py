# Copy of experiments/audit-2026-12-08/merge/bt.py; the one change: green() reads green-only (2-D) plane files.
"""Band transfer of a master against the frames at each tile's own focus (merge lane, audit 2026-12-08).

  python bt.py <config.json> <out.json>

config: {"masters": {arm: master.tiff, ...}, "ref": arm whose lattice the tiles are on (default "def"),
         "frames": {"<k>": single-plane master.tiff, ...}, "tiles": [[x, y, a], ...], "T": 128}

Domain: linear green (channel 1) of the linear masters, float64. Per tile (T x T master px at x, y):
  * each frame F_k (k = a, a + 1, the planes either side of the depth map's fractional focus) is put
    on the arm's lattice by a similarity fitted per plane (see fit_similarity) and a quintic-spline
    resampling, then a residual sub-pixel shift per tile (skimage phase_cross_correlation, upsample 50,
    band-passed tile) applied as a Fourier phase ramp to a window 32 px larger on each side; the
    spline's mean response per bin (spline_response) is divided out of the planes' spectra;
  * the capture lane's unit (capture/bands.py): Hann window, tile mean removed, contrast power (divided
    by the window energy and the tile's own mean squared, so a gain between master and plane cancels),
    bands B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cycles per photosite, axis bins left out;
  * S   = Re sum A conj(B) over the band         (common signal of the two planes, noise-free)
    N   = (P_A + P_B) / 2 - S                    (one plane's noise plus the planes' difference)
    T   = Re sum M conj((A + B) / 2) / S         (detail transfer of arm M)
    U   = (P_M - T^2 S) / N                      (arm power that is not the planes' detail, in plane noise)
    bias = N / (2 S)                             (the most T can read high if M copies one plane's noise)
Plants (scored as extra arms, from the ref arm): blur (Gaussian sigma 0.4 px), noise (white, sd equal to
the tile's plane-noise estimate), blend (mean of the arm shifted +-0.25 px in x), selfA (M = plane a
itself), defocus3 (M = plane a - 3, when rendered). Each must move T or U the way the docstring of the
results says, or the run is not used.
"""
import json
import pathlib
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage
from skimage.registration import phase_cross_correlation

cfg = json.load(open(sys.argv[1]))
T = cfg.get('T', 256)
P = 32
R = T + 2 * P
ref = cfg.get('ref', 'def')
masters = {k: tifffile.memmap(p) for k, p in cfg['masters'].items()}
frames = {str(k): tifffile.memmap(p) for k, p in cfg['frames'].items()}
H, W = masters[ref].shape[:2]
# the capture lane's shared unit (experiments/audit-2026-12-08/capture/bands.py): bands in cycles per
# photosite, bins within 1.5 bins of either axis left out, contrast power (tile mean removed, Hann,
# divided by the window energy and the tile mean squared)
BANDS = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.50)}
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
fr = np.hypot(fy, fx)
axis = (np.abs(fy) < 1.5 / T) | (np.abs(fx) < 1.5 / T)
masks = {b: (fr >= lo) & (fr < hi) & ~axis for b, (lo, hi) in BANDS.items()}
hann = np.outer(np.hanning(T), np.hanning(T))


def green(mm, x, y, w, h):
    hh, ww = mm.shape[:2]
    ya, yb, xa, xb = max(0, y), min(hh, y + h), max(0, x), min(ww, x + w)
    out = np.zeros((h, w))
    if yb > ya and xb > xa:
        src = mm[ya:yb, xa:xb] if mm.ndim == 2 else mm[ya:yb, xa:xb, 1]  # edges lane: green-only planes
        out[ya - y:yb - y, xa - x:xb - x] = np.asarray(src, np.float64)
    return out


bp = lambda g: ndimage.gaussian_filter(g, 1.0) - ndimage.gaussian_filter(g, 4.0)


def fshift(img, dy, dx):
    """Shift by (dy, dx) px with a Fourier phase ramp (circular; the window's margin absorbs wrap)."""
    ky = np.fft.fftfreq(img.shape[0])[:, None]
    kx = np.fft.fftfreq(img.shape[1])[None, :]
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-2j * np.pi * (ky * dy + kx * dx))).real


WE = float((hann ** 2).sum())


CW = None  # the current tile's shared clip window (None: Hann alone)


def spec(t):
    """Spectrum in contrast units: |spec|^2 summed over a band is the capture lane's contrast power."""
    t = t[P:P + T, P:P + T]
    if CW is None:
        m = max(t.mean(), 1e-3)
        return np.fft.fft2((t - m) * hann) / (m * np.sqrt(WE))
    w = hann * CW
    m = max((t * w).sum() / w.sum(), 1e-3)
    return np.fft.fft2((t - m) * w) / (m * np.sqrt(float((w ** 2).sum())))


# Each single plane is rendered in its own geometry (STREHL_ONLY_FRAME re-solves alignment for one frame:
# identity), the master in the stack's (reference plane, breathing scale, coverage scale). Fit a similarity
# per plane, master <- plane, from phase-correlation shifts of 512 px windows on a grid (band-passed green,
# a 4-sigma outlier rejection, three passes), then resample the plane's window with a quintic spline
# (scipy map_coordinates order 5). The spline's own loss is measured per band on the ref arm
# (spline_loss below) and divided out of T.
from scipy.ndimage import map_coordinates


def fit_similarity(k):
    mm = frames[k]
    pts, dst = [], []
    for cy in range(512, H - 512, 640):
        for cx in range(512, W - 512, 640):
            a = bp(green(masters[ref], cx - 256, cy - 256, 512, 512))
            if a.std() < 1e-6:
                continue
            f = bp(green(mm, cx - 256, cy - 256, 512, 512))
            sh, err, _ = phase_cross_correlation(a, f, upsample_factor=10, normalization=None)
            # a(p) ~ f(p - sh): master point p sees plane point p - sh
            pts.append((cx + 0.5, cy + 0.5))
            dst.append((cx + 0.5 - sh[1], cy + 0.5 - sh[0]))
    pts, dst = np.array(pts), np.array(dst)
    keep = np.ones(len(pts), bool)
    for _ in range(3):
        # plane = s R master + t: u = a x - b y + c, v = b x + a y + d
        X = np.zeros((2 * keep.sum(), 4))
        P_, D_ = pts[keep], dst[keep]
        X[0::2] = np.c_[P_[:, 0], -P_[:, 1], np.ones(len(P_)), np.zeros(len(P_))]
        X[1::2] = np.c_[P_[:, 1], P_[:, 0], np.zeros(len(P_)), np.ones(len(P_))]
        y = D_.reshape(-1)
        q = np.linalg.lstsq(X, y, rcond=None)[0]
        pred = np.c_[q[0] * pts[:, 0] - q[1] * pts[:, 1] + q[2], q[1] * pts[:, 0] + q[0] * pts[:, 1] + q[3]]
        r = np.hypot(*(pred - dst).T)
        sd = 1.4826 * np.median(r[keep]) + 0.05
        keep = r < 4 * sd
    return q, float(np.sqrt(np.mean(r[keep] ** 2))), int(keep.sum()), len(pts)


NATIVE = cfg.get('frames_native', False)  # planes rendered through the stack's own map (mkmap.py)
sim = {}
for k in ([] if NATIVE else frames):
    q, rms, n, tot = fit_similarity(k)
    sim[k] = q
    print('plane', k, 'similarity scale-1 %.5f rot %.5f t (%.2f, %.2f) px; rms %.3f px over %d of %d windows' % (
        np.hypot(q[0], q[1]) - 1, np.arctan2(q[1], q[0]), q[2], q[3], rms, n, tot), flush=True)


def resample(img_mm, q, x, y, w, h):
    """Window of the plane resampled onto master px (x .. x + w, y .. y + h), quintic spline."""
    yy, xx = np.mgrid[y:y + h, x:x + w].astype(np.float64)
    u = q[0] * (xx + 0.5) - q[1] * (yy + 0.5) + q[2] - 0.5
    v = q[1] * (xx + 0.5) + q[0] * (yy + 0.5) + q[3] - 0.5
    x0, y0 = int(np.floor(u.min())) - 8, int(np.floor(v.min())) - 8
    x1, y1 = int(np.ceil(u.max())) + 9, int(np.ceil(v.max())) + 9
    src = green(img_mm, x0, y0, x1 - x0, y1 - y0)
    return map_coordinates(src, [v - y0, u - x0], order=5, mode='reflect')


def spline_response():
    """Per FFT bin of a T tile: E_phi |h_phi(fx)| E_phi |h_phi(fy)| of the order-5 spline resampler, measured
    on 1-D cosines (a cosine of frequency f sampled at n + phi against the exact value), 64 phases."""
    f1 = np.abs(np.fft.fftfreq(T))
    n = np.arange(4096, dtype=np.float64)
    resp = np.ones(len(f1))
    for i, f in enumerate(f1):
        if f == 0:
            continue
        sig = np.cos(2 * np.pi * f * n)
        acc = 0.0
        for ph in (np.arange(64) + 0.5) / 64:
            got = map_coordinates(sig, [n[64:-64] + ph], order=5, mode='reflect')
            want = np.cos(2 * np.pi * f * (n[64:-64] + ph))
            # amplitude of the sampled cosine at the same phase (least squares on cos and sin)
            Z = np.c_[want, np.sin(2 * np.pi * f * (n[64:-64] + ph))]
            c = np.linalg.lstsq(Z, got, rcond=None)[0]
            acc += np.hypot(*c)
        resp[i] = acc / 64
    return resp[:, None] * resp[None, :]


HS = np.ones((T, T)) if NATIVE else spline_response()


def frame_win(k, x, y, target):
    """Plane k's window on the arm's lattice, then a residual sub-pixel shift per tile (Fourier)."""
    f = green(frames[k], x - P, y - P, R, R) if NATIVE else resample(frames[k], sim[k], x - P, y - P, R, R)
    s, err, _ = phase_cross_correlation(bp(target)[P // 2:-P // 2, P // 2:-P // 2],
                                        bp(f)[P // 2:-P // 2, P // 2:-P // 2], upsample_factor=50,
                                        normalization=None)
    if np.max(np.abs(s)) > 6:
        s = np.zeros(2)
    return fshift(f, s[0], s[1]), [float(s[0]), float(s[1])]


# Planes whose planted render fused no highlight companion (the stack shoots one every 2 planes and
# the other half borrow the nearest plane's, which a planted map leaves unplaced): such a plane is the
# base exposure alone and is flat where the base clips. Where a tile's pair includes one, the clipped
# region (any channel above CLIP_FRAC of that plane's own per-channel ceiling, grown 6 px, edge
# softened 2 px) is windowed out of every arm, plane and plant alike (one shared window, so the
# estimators still compare like with like); the tile then speaks for its unclipped content only.
CLIP_FRAC = cfg.get('clip_frac', 0.7)
base_only, ceiling = set(), {}
for k, pth in cfg['frames'].items():
    log = pathlib.Path(pth).parent / 'log.txt'
    if log.exists() and re.search(r'highlights\s+: 0 planes fused .* 1 the base exposure alone', log.read_text(errors='replace')):
        base_only.add(str(k))
        sub = np.asarray(frames[str(k)][::8, ::8], np.float64).reshape(-1, 3)
        ceiling[str(k)] = np.percentile(sub, 99.99, axis=0)
print('base-only planes (no highlight companion fused):', sorted(base_only, key=int))


def clip_window(ks, x, y):
    m = np.zeros((T, T), bool)
    for k in ks:
        if k in base_only:
            w = np.asarray(frames[k][max(0, y):y + T, max(0, x):x + T], np.float64)
            c = (w / ceiling[k][None, None, :] > CLIP_FRAC).any(axis=2)
            m[:c.shape[0], :c.shape[1]] |= c
    if not m.any():
        return None
    m = ndimage.binary_dilation(m, iterations=6)
    return 1.0 - ndimage.gaussian_filter(m.astype(np.float64), 2.0)


def bandsum(z):
    return {b: float(z[m].sum()) for b, m in masks.items()}


res = {'similarity': {k: list(map(float, v)) for k, v in sim.items()}, 'bands': BANDS, 'T': T, 'tiles': []}
rng = np.random.default_rng(7)
for t in cfg['tiles'] + [g + ['ground'] for g in cfg.get('ground', [])]:
    x, y, a = t[:3]
    kind = t[3] if len(t) > 3 else 'subject'
    ka, kb = str(a), str(a + 1)
    if ka not in frames or kb not in frames:
        continue
    CW = clip_window((ka, kb), x, y)
    kept = 1.0 if CW is None else float((hann * CW).sum() / hann.sum())
    if kept < cfg.get('min_kept', 0.4):
        print(x, y, a, kind, 'skipped: %.2f of the window left after the base-only clip mask' % kept)
        continue
    win = {arm: green(mm, x - P, y - P, R, R) for arm, mm in masters.items()}
    ref_w = win[ref]
    A, sa = frame_win(ka, x, y, ref_w)
    B, sb = frame_win(kb, x, y, ref_w)
    FA, FB = spec(A) / HS, spec(B) / HS  # the spline resampling's mean response divided out per bin
    S = bandsum((FA * np.conj(FB)).real)
    PA, PB = bandsum(np.abs(FA) ** 2), bandsum(np.abs(FB) ** 2)
    N = {b: (PA[b] + PB[b]) / 2 - S[b] for b in BANDS}
    # plants from the ref arm
    # white noise of sd s gives s^2 / mean^2 per bin after the scaling in spec(): plant one plane's B3 noise
    tw = hann if CW is None else hann * CW  # the mean spec() divides by, so the plant reads back as 1
    mloc = max(float((ref_w[P:P + T, P:P + T] * tw).sum() / tw.sum()) if CW is not None else ref_w[P:P + T, P:P + T].mean(), 1e-3)
    sd = float(np.sqrt(max(N['B3'], 0) / masks['B3'].sum()) * mloc) if N['B3'] > 0 else 0.0
    plants = {
        'plant-blur0.4': ndimage.gaussian_filter(ref_w, 0.4),
        'plant-noise': ref_w + rng.normal(0, 1, ref_w.shape) * sd,
        'plant-blend0.25': 0.5 * (fshift(ref_w, 0, 0.25) + fshift(ref_w, 0, -0.25)),
        'plant-selfA': A,
    }
    kd = str(a - 3)
    if kd in frames:
        plants['plant-defocus3'], _ = frame_win(kd, x, y, ref_w)  # (its spectrum is not divided by HS)
    # registration control: plane b against itself moved by a known (0.2, -0.3) px must read it back
    rc, _, _ = phase_cross_correlation(bp(fshift(B, 0.2, -0.3))[P // 2:-P // 2, P // 2:-P // 2],
                                       bp(B)[P // 2:-P // 2, P // 2:-P // 2], upsample_factor=50,
                                       normalization=None)
    row = {'x': x, 'y': y, 'a': a, 'kind': kind, 'window_kept': kept, 'reg_check': [float(rc[0]), float(rc[1])], 'shift_a': sa, 'shift_b': sb, 'S': S, 'N': N, 'PA': PA, 'PB': PB,
           'mean': float(ref_w[P:P + T, P:P + T].mean()), 'arms': {}}
    # each arm registered to the frames too (its own sub-pixel placement against plane a)
    for arm, w in list(win.items()) + list(plants.items()):
        if arm != ref and not arm.startswith('plant'):
            s, _, _ = phase_cross_correlation(bp(ref_w)[P // 2:-P // 2, P // 2:-P // 2],
                                              bp(w)[P // 2:-P // 2, P // 2:-P // 2], upsample_factor=50,
                                              normalization=None)
            if np.max(np.abs(s)) <= 6:
                w = fshift(w, s[0], s[1])
        FM = spec(w) / HS if arm in ('plant-selfA', 'plant-defocus3') else spec(w)
        C = bandsum((FM * np.conj(0.5 * (FA + FB))).real)
        PM = bandsum(np.abs(FM) ** 2)
        row['arms'][arm] = {'C': C, 'PM': PM, 'm': float(w[P:P + T, P:P + T].mean())}  # edges lane: each arm's tile mean (review row 9)
    res['tiles'].append(row)
    print(x, y, a, kind, 'S_B2 %.3g N_B2 %.3g T_B2(%s) %.3f' % (S['B2'], N['B2'], ref, row['arms'][ref]['C']['B2'] / S['B2'] if S['B2'] > 0 else float('nan')), flush=True)
json.dump(res, open(sys.argv[2], 'w'))
