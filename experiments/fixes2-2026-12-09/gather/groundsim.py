"""Why a sharper gather reads worse on a black ground (gather lane, fix round 2 of 2026-12-09). DERIVED.

  python groundsim.py [--frames=8] [--size=512] [--seed=3]

The first round measured keys-1.0 against Catmull-Rom on the butterfly's dark ground: B1 power 1.36x
although both kernels are flat in B1, and B2 at matched ground noise -8 %. Hypothesis: the gather's
output is written back as a u16 CFA code and extracted as (code - black).max(0), so on a ground at
black the gathered noise is clamped at zero (half-wave rectified); a kernel with larger negative lobes
puts more high-frequency noise power through the clamp, and rectification moves part of it into every
band (and adds a mean). A linear-noise instrument then reads the sharper kernel's ground as noisier in
B1 and B2 than its linear transfer says, so "matched ground noise" penalises it.

Simulation: white Gaussian noise (sd 1) at mean mu (in sd units) on a photosite grid, gathered at the
assembly's drifting sub-pixel phase (coverage scale 0.9932, independent random origin per frame) with
Catmull-Rom (a = -1/2) and Keys a = -1, rounded and clamped at zero (or not: the linear control),
averaged over --frames frames (the fold's averaging on a flat ground), band powers B1 0.06-0.15, B2
0.15-0.30, B3 0.30-0.50 cycles per photosite on the mean-removed field (Hann). Prints keys / CR power
per band, clamped and linear, for several mu.
"""
import sys

import numpy as np

opt = {a[2:].split('=')[0]: a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--')}
K, N, seed = int(opt.get('frames', 8)), int(opt.get('size', 512)), int(opt.get('seed', 3))
rng = np.random.default_rng(seed)


def keys(a, f):
    f2, f3 = f * f, f * f * f
    c = [(a, -2 * a, a, 0.0), (a + 2, -(a + 3), 0.0, 1.0), (-(a + 2), 2 * a + 3, -a, 0.0), (-a, a, 0.0, 0.0)]
    return [((c3 * f3 + c2 * f2) + c1 * f) + c0 for c3, c2, c1, c0 in c]


def gather(src, a, fx, fy):
    n = src.shape[0] - 3
    wx, wy = keys(a, fx), keys(a, fy)
    acc = np.zeros((n, n))
    for dy in range(4):
        r = sum(src[dy:dy + n, dx:dx + n] * wx[dx] for dx in range(4))
        acc += r * wy[dy]
    return acc


T = N - 3
fr = np.hypot(np.fft.fftfreq(T)[:, None], np.fft.fftfreq(T)[None, :])
bands = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.50)}
hann = np.outer(np.hanning(T), np.hanning(T))


def powers(img):
    F = np.abs(np.fft.fft2((img - img.mean()) * hann)) ** 2
    return {b: F[(fr >= lo) & (fr < hi)].sum() for b, (lo, hi) in bands.items()}


s = 1.0 - 0.9932
jj, ii = np.meshgrid(np.arange(T), np.arange(T))
print(f'{K} frames, {N} px; keys-1.0 / Catmull-Rom band power on the averaged ground')
print('  mu/sd  clamped: B1     B2     B3   | linear: B1     B2     B3   | zero share (CR, keys)')
for mu in (0.0, 0.5, 1.0, 2.0, 4.0):
    acc = {(a, c): np.zeros((T, T)) for a in (-0.5, -1.0) for c in (True, False)}
    zeros = {-0.5: 0.0, -1.0: 0.0}
    for _ in range(K):
        src = mu + rng.standard_normal((N, N))
        fx = np.mod(jj * s + rng.random(), 1.0)
        fy = np.mod(ii * s + rng.random(), 1.0)
        for a in (-0.5, -1.0):
            g = gather(src, a, fx, fy)
            q = np.maximum(np.round(g * 8.0) / 8.0, 0.0)  # 1/8 sd quantum, clamped at black
            zeros[a] += np.mean(q == 0) / K
            acc[(a, True)] += q / K
            acc[(a, False)] += g / K
    pc = {a: powers(acc[(a, True)]) for a in (-0.5, -1.0)}
    pl = {a: powers(acc[(a, False)]) for a in (-0.5, -1.0)}
    rc = '  '.join(f'{pc[-1.0][b] / pc[-0.5][b]:.3f}' for b in bands)
    rl = '  '.join(f'{pl[-1.0][b] / pl[-0.5][b]:.3f}' for b in bands)
    print(f'  {mu:4.1f}            {rc} |         {rl} | {zeros[-0.5]:.2f} {zeros[-1.0]:.2f}')
