"""Second review: ceilings and noise on the lane's repaired plant (plant2.py, imported unchanged).

    python -I r2-analyse.py <lane matched-fusion dir> <plant dir> <out.json> [variants, comma-separated]

Needs, per variant v in (flat, rough, mixed-flat, bright-flat, dim-flat) and its second realisation v2 where
present: planes-s0.f32, truth.f32, meta.json (r2-gen.py) and the engine's folds out-s0-a0.f32, out-s0-fa.f32
(the lane's ignored test `plant_fold`). Also noise-flat (no scene) for the noise unit of the Python source.

Arms scored (error against the planted scene after the best gain per 128 px tile and 0.03 ring, over A0's):
  oracle      the lane's: sum H Y / sum H^2 with the true transfer, every plane alike (flat depth only)
  oracle-v    the same with item 2: each plane's true transfer (the softened single shots included) and
              variance, sum (H/v) Y / sum (H^2/v) (mixed-flat only)
  oracle-z    the depth-known oracle on the rough surface: per frequency bin of the plant, the local transfer
              h(x) = exp(-(k - D(x))^2 / 2 s^2) from the planted depth, sum h Y_b / sum h^2
  srcA        source A done in Python on the full-resolution green, outside the engine's geometry: per 0.025
              cycles/photosite bin from 0.25 to 0.50, a plane's pooled bin energy (box radius 8 px) less its
              expected noise (from noise-flat), admitted above 1.5 times it, amplitude weights a_k =
              sqrt(e - v u), estimate A sum (a/v) Y / sum (a^2/v) with A the largest a; below 0.25 cycles/photosite
              A0's own output. v from the plant's mix where it has one (srcA-v) and 1 otherwise (srcA).
Noise at matched transfer (two realisations, B3): per tile and ring, signal the cross spectrum of the two
folds, noise the mean auto spectrum less it; the arm's noise scaled by A0's signal over its own, over A0's.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, sys.argv[1])
import plant2 as P  # noqa: E402

D = pathlib.Path(sys.argv[2])
OUT = sys.argv[3]
N = P.N
FR = P.FR


def load_planes(v):
    meta = json.loads((D / v / 'meta.json').read_text())
    a = np.fromfile(D / v / 'planes-s0.f32', dtype='<f4').reshape(len(meta['ks']), N, N).astype(np.float64)
    return meta, a


def load(v, name):
    return np.fromfile(D / v / name, dtype='<f4').reshape(N, N).astype(np.float64)


def finish(F):
    out = np.fft.ifft2(F).real
    return out


def oracle_flat(planes, meta, varaware):
    s = P.width(FR)
    soft = np.exp(-2 * np.pi ** 2 * 0.25 * FR ** 2)
    mix = meta['mix']
    num = np.zeros((N, N), complex)
    den = np.zeros((N, N))
    for j, (k, y) in enumerate(zip(meta['ks'], planes)):
        H = np.exp(-(k - P.D_FLAT) ** 2 / (2 * s * s))
        v = 1.0
        if varaware and mix is not None:
            v = mix[j]
            if v >= 4.0:
                H = H * soft
        num += (H / v) * np.fft.fft2(y)
        den += H * H / v
    num[0, 0] = den[0, 0] = 1.0
    out = finish(num / den)
    return out + P.MEAN - out.mean()


def oracle_depth(planes, meta):
    dep = P.rough_depth(11)
    edges = np.linspace(0.02, 0.49, 25)
    Fk = [np.fft.fft2(y) for y in planes]
    total = np.zeros((N, N))
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (FR >= lo) & (FR < hi)
        s = P.width(0.5 * (lo + hi))
        num = np.zeros((N, N))
        den = np.zeros((N, N))
        for k, F in zip(meta['ks'], Fk):
            h = np.exp(-(k - dep) ** 2 / (2 * s * s))
            num += h * np.fft.ifft2(F * m).real
            den += h * h
        total += num / np.maximum(den, 1e-12)
    return total + P.MEAN


def box(a, r):
    c = np.cumsum(np.cumsum(np.pad(a, ((r + 1, r), (r + 1, r)), mode='wrap'), 0), 1)
    n = 2 * r + 1
    return (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)


EDGES_A = np.arange(0.25, 0.5001, 0.025)
_unit = {}


def noise_unit():
    if not _unit:
        meta, planes = load_planes('noise-flat')
        for lo, hi in zip(EDGES_A[:-1], EDGES_A[1:]):
            m = (FR >= lo) & (FR < hi)
            _unit[lo] = float(np.mean([np.mean(np.fft.ifft2(np.fft.fft2(y) * m).real ** 2) for y in planes]))
        _unit['sigma'] = meta['sigma']
    return _unit


def source_a(planes, meta, a0, use_v):
    unit = noise_unit()
    scale = (meta['sigma'] / unit['sigma']) ** 2
    mix = meta['mix'] if (use_v and meta['mix'] is not None) else [1.0] * len(planes)
    Fk = [np.fft.fft2(y) for y in planes]
    M = np.zeros((N, N), bool)
    total = np.zeros((N, N))
    for lo, hi in zip(EDGES_A[:-1], EDGES_A[1:]):
        m = (FR >= lo) & (FR < hi)
        M |= m
        u = unit[lo] * scale
        Yb = [np.fft.ifft2(F * m).real for F in Fk]
        amp = []
        for y, v in zip(Yb, mix):
            e = box(y * y, 8)
            amp.append(np.where(e > 1.5 * v * u, np.sqrt(np.maximum(e - v * u, 0)), 0.0))
        A = np.max(amp, axis=0)
        num = sum((a / v) * y for a, y, v in zip(amp, Yb, mix))
        den = sum(a * a / v for a, v in zip(amp, mix))
        a0b = np.fft.ifft2(np.fft.fft2(a0) * m).real
        total += np.where(den > 0, A * num / np.maximum(den, 1e-30), a0b)
    return np.fft.ifft2(np.fft.fft2(a0) * ~M).real + total


def tile_spectra(img):
    T = 128
    win = np.outer(np.hanning(T), np.hanning(T))
    return [np.fft.fft2((img[y:y + T, x:x + T] - img[y:y + T, x:x + T].mean()) * win)
            for y in range(0, N, T) for x in range(0, N, T)]


T = 128
fyT = np.fft.fftfreq(T)[:, None]
fxT = np.fft.fftfreq(T)[None, :]
LAB = np.digitize(np.hypot(fyT, fxT), np.arange(0.0, 0.5 + 1e-9, 0.03)) - 1
NR = len(np.arange(0.0, 0.5 + 1e-9, 0.03)) - 1
CEN = (np.arange(NR) + 0.5) * 0.03
BOR = np.array([next((b for b, (lo, hi) in enumerate(P.BANDS) if lo <= f < hi), -1) for f in CEN])
OK = (LAB >= 0) & (LAB < NR)


def per_tile_rings(Sa, Sb):
    return np.array([np.bincount(LAB[OK], (a * np.conj(b)).real[OK], NR) for a, b in zip(Sa, Sb)])


def noise_matched(ref1, ref2, arm1, arm2):
    """B1 / B2 / B3 noise at matched transfer, arm over ref, per tile and ring, summed."""
    R1, R2, A1, A2 = map(tile_spectra, (ref1, ref2, arm1, arm2))
    sr = per_tile_rings(R1, R2)
    nr = 0.5 * (per_tile_rings(R1, R1) + per_tile_rings(R2, R2)) - sr
    sa = per_tile_rings(A1, A2)
    na = 0.5 * (per_tile_rings(A1, A1) + per_tile_rings(A2, A2)) - sa
    out = []
    for b in range(3):
        sel = (BOR == b)[None, :] & (sr > 0) & (sa > 0)
        out.append(float((na * sr / np.where(sa > 0, sa, 1))[sel].sum() / nr[sel].sum()))
    return out


res = {}
VARS = sys.argv[4].split(',') if len(sys.argv) > 4 else ['flat', 'rough', 'mixed-flat', 'bright-flat', 'dim-flat']
for v in VARS:
    meta, planes = load_planes(v)
    truth = load(v, 'truth.f32')
    arms = {'a0': load(v, 'out-s0-a0.f32'), 'fa': load(v, 'out-s0-fa.f32'),
            'fa-gateoff': load(v, 'out-s0-fa-gateoff.f32')}
    if meta['depth'] == 'flat':
        arms['oracle'] = oracle_flat(planes, meta, False)
        if meta['mix'] is not None:
            arms['oracle-v'] = oracle_flat(planes, meta, True)
    else:
        arms['oracle-z'] = oracle_depth(planes, meta)
    arms['srcA'] = source_a(planes, meta, arms['a0'], False)
    if meta['mix'] is not None:
        arms['srcA-v'] = source_a(planes, meta, arms['a0'], True)
    e0, sig = P.tring(arms['a0'], truth)
    row = {'a0_err_over_signal': (e0 / sig).tolist(), 'error_over_a0': {}}
    for a, est in arms.items():
        row['error_over_a0'][a] = (P.tring(est, truth)[0] / e0).tolist()
    v2 = v + '2'
    if (D / v2 / 'out-s0-a0.f32').exists():
        m2, p2 = load_planes(v2)
        arms2 = {'a0': load(v2, 'out-s0-a0.f32'), 'fa': load(v2, 'out-s0-fa.f32')}
        if 'oracle' in arms:
            arms2['oracle'] = oracle_flat(p2, m2, False)
        if 'oracle-v' in arms:
            arms2['oracle-v'] = oracle_flat(p2, m2, True)
        if 'oracle-z' in arms:
            arms2['oracle-z'] = oracle_depth(p2, m2)
        arms2['srcA'] = source_a(p2, m2, arms2['a0'], False)
        if 'srcA-v' in arms:
            arms2['srcA-v'] = source_a(p2, m2, arms2['a0'], True)
        row['noise_at_matched_transfer'] = {a: noise_matched(arms['a0'], arms2['a0'], arms[a], arms2[a])
                                            for a in arms2}
    res[v] = row
    print(v, 'A0 err/signal', ' / '.join('%.2e' % x for x in row['a0_err_over_signal']), flush=True)
    for a, r in row['error_over_a0'].items():
        nm = row.get('noise_at_matched_transfer', {}).get(a)
        print('  %-9s error over A0 %s%s' % (a, ' / '.join('%.3f' % x for x in r),
                                             '' if nm is None else ';  noise at matched transfer ' + ' / '.join('%.3f' % x for x in nm)),
              flush=True)
json.dump(res, open(OUT, 'w'), indent=1)
