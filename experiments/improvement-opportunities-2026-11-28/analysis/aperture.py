"""Aperture series at one focus position on the dragonfly wing (rig script l2-aperture.txt).

  python aperture.py <folder> <out folder> [prefix] [index of the f/8 frame]

Frames <prefix>-1.ARW (f/5.6) and six more from the given index (f/8 .. f/45).

Measures, against the wide-open frame (f/5.6):
  1. the light each aperture passes against the nominal 1/N^2 (median over sites that are
     well exposed and smooth in both frames);
  2. per 128 px sensor tile, the green detail energy in three bands, less the noise the model
     predicts for that tile's level, so that tiles gaining detail (depth of field) and tiles
     losing it (diffraction) can be counted;
  3. the level ratio at glints against the level ratio on the rest (does a small aperture
     keep, lose or strengthen the specular light?).
Registration: each frame is registered to the wide-open one (translation + scale about the
centre) on a 1/8 scale low-pass green before any site comparison.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

import raws

PREFIX = sys.argv[3] if len(sys.argv) > 3 else 'a'
F8 = int(sys.argv[4]) if len(sys.argv) > 4 else 8
FRAMES = {  # index: (nominal N, seconds, ISO)
    1: (5.6, 2.5, 100), F8: (8, 5, 100), F8 + 1: (11, 10, 100), F8 + 2: (16, 20, 100),
    F8 + 3: (22, 20, 200), F8 + 4: (32, 20, 400), F8 + 5: (45, 20, 800)}
GAIN_DN_PER_E = 0.404
READ_DN = 1.3

folder, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)


def green(d):
    p = raws.planes(d)
    return p['G1'], p['G2']


def bandpass(a, lo, hi):
    """Difference of Gaussians on a half-resolution plane; sigmas in half-res px."""
    return ndimage.gaussian_filter(a, lo) - ndimage.gaussian_filter(a, hi)


def band_noise_gain(lo, hi, n=512, seed=1):
    r = np.random.default_rng(seed).standard_normal((n, n)).astype(np.float32)
    return float(np.var(bandpass(r, lo, hi)))


BANDS = {'fine': (0.6, 1.2), 'mid': (1.2, 2.4), 'coarse': (2.4, 4.8)}
NOISE = {k: band_noise_gain(*v) for k, v in BANDS.items()}
T = 64  # half-res tile = 128 sensor px


def tiles(a, f=np.mean):
    h, w = a.shape[0] // T * T, a.shape[1] // T * T
    return f(a[:h, :w].reshape(h // T, T, w // T, T), axis=(1, 3))


def register(ref, mov):
    """Translation of `mov` against `ref` by phase correlation on a 1/4 low-pass (half-res px)."""
    a = ndimage.zoom(ndimage.gaussian_filter(ref, 3), 0.25, order=1)
    b = ndimage.zoom(ndimage.gaussian_filter(mov, 3), 0.25, order=1)
    a = a - a.mean()
    b = b - b.mean()
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    fa, fb = np.fft.rfft2(a * win), np.fft.rfft2(b * win)
    c = fa * np.conj(fb)
    c /= np.abs(c) + 1e-9
    r = np.fft.irfft2(c, s=a.shape)
    y, x = np.unravel_index(np.argmax(r), r.shape)
    def sub(v, i, n):
        l, m, h = v[(i - 1) % n], v[i], v[(i + 1) % n]
        d = (l - h) / (2 * (l - 2 * m + h) + 1e-12)
        return ((i + d + n / 2) % n) - n / 2
    dy = sub(r[:, x], y, r.shape[0]) * 4
    dx = sub(r[y, :], x, r.shape[1]) * 4
    return float(dy), float(dx)


ref = raws.load(folder / ('%s-1.ARW' % PREFIX))
g1r, g2r = green(ref)
clip_ref = raws.clip_planes(ref)
n0, t0, iso0 = FRAMES[1]
report = {'bands_sigma_halfres_px': BANDS, 'band_noise_gain': NOISE, 'frames': {}}
level_ref = ndimage.gaussian_filter(g1r, 4)
rough_ref = np.abs(bandpass(g1r, 1.2, 4.8))
energy = {}
for idx, (n, t, iso) in FRAMES.items():
    d = raws.load(folder / ('%s-%d.ARW' % (PREFIX, idx)))
    g1, g2 = green(d)
    dy, dx = register(g1r, g1) if idx != 1 else (0.0, 0.0)
    g1s = ndimage.shift(g1, (dy, dx), order=1, mode='nearest') if idx != 1 else g1
    clip = raws.clip_planes(d)['G1']
    # 1. light passed against nominal.
    level = ndimage.gaussian_filter(g1s, 4)
    full = raws.PIN - 512.0
    ok = (level_ref > 0.02 * full) & (level_ref < 0.5 * full) & (level > 0.01 * full) & (level < 0.6 * full) \
        & (rough_ref < 0.05 * level_ref)
    measured = float(np.median(level[ok] / level_ref[ok])) if ok.sum() > 5000 else float('nan')
    nominal = (t * iso / (t0 * iso0)) * (n0 / n) ** 2
    # 2. band energies per tile, noise removed. Per-site variance in DN^2 = gain * signal + read^2,
    #    scaled by the ISO's gain.
    k = GAIN_DN_PER_E * iso / 100.0
    var_site = np.maximum(g1s, 0) * k + (READ_DN * iso / 100.0) ** 2
    rec = {}
    for name, (lo, hi) in BANDS.items():
        e = tiles(bandpass(g1s, lo, hi) ** 2)
        e_noise = tiles(var_site) * NOISE[name]
        rec[name] = (e - e_noise) / (measured if np.isfinite(measured) else nominal) ** 2
    energy[idx] = rec
    # 3. glints against the rest: ratio of smoothed level, split by the wide-open level.
    ratio = level / np.maximum(level_ref, 1.0) / measured
    bright = (level_ref > 0.25 * full) & ~clip_ref['G1'] & ~clip
    dim = (level_ref > 0.01 * full) & (level_ref < 0.05 * full)
    report['frames'][str(idx)] = {
        'N': n, 'seconds': t, 'iso': iso, 'shift_halfres_px': [dy, dx],
        'light_vs_wide_open_measured': measured, 'nominal': nominal,
        'transmission_vs_nominal': measured / nominal if np.isfinite(measured) else None,
        'sites_for_light': int(ok.sum()),
        'pinned_green_share': float(clip.mean()),
        'ratio_bright_median': float(np.median(ratio[bright])) if bright.sum() else None,
        'ratio_bright_p10_p90': [float(np.percentile(ratio[bright], q)) for q in (10, 90)] if bright.sum() else None,
        'ratio_dim_median': float(np.median(ratio[dim])) if dim.sum() else None,
        'ratio_dim_p10_p90': [float(np.percentile(ratio[dim], q)) for q in (10, 90)] if dim.sum() else None,
        'bright_sites': int(bright.sum()), 'dim_sites': int(dim.sum())}

# Tiles with real signal in the wide-open frame or any other: fine band above 4x its noise.
k0 = GAIN_DN_PER_E
noise_ref = tiles(np.maximum(g1r, 0) * k0 + READ_DN ** 2)
summary = {}
for name in BANDS:
    base = energy[1][name]
    floor = 3 * noise_ref * NOISE[name] / np.sqrt(T * T / 8)  # rough sd of the tile's noise energy estimate
    rows = {}
    for idx in FRAMES:
        if idx == 1:
            continue
        e = energy[idx][name]
        signal = (base > floor) | (e > floor)
        gain = e[signal] / np.maximum(base[signal], floor[signal])
        focused = base > np.percentile(base[base > floor], 80) if (base > floor).sum() > 20 else base > floor
        rows[str(FRAMES[idx][0])] = {
            'tiles_with_signal': int(signal.sum()),
            'tiles_gaining_2x': int((gain > 2).sum()), 'tiles_losing_2x': int((gain < 0.5).sum()),
            'median_ratio_all': float(np.median(gain)),
            'median_ratio_on_wide_open_sharpest_fifth': float(np.median(e[focused] / base[focused])),
            'total_energy_ratio': float(e[signal].sum() / base[signal].sum())}
    summary[name] = rows
report['tile_band_energy_vs_wide_open'] = summary
np.savez_compressed(out / 'aperture-tiles.npz', **{'%s_%d' % (b, i): energy[i][b] for i in FRAMES for b in BANDS})
(out / 'aperture.json').write_text(json.dumps(report, indent=1))
print(json.dumps(report, indent=1))
