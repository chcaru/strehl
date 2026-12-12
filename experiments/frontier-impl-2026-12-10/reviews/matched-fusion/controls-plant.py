"""Controls on the lane's plant (review). Uses the dump of `review_plant_dump`.

    python -I controls-plant.py <dump dir> <out.json>

1. Calibration in the protocol's crisp bands: one plane's noise over the scene's signal, B1 0.06-0.15,
   B2 0.15-0.30, B3 0.30-0.48, next to the lane's stand-in figure (the butterfly: 8.1e-4 / 1.0e-2 / 0.33).
   A plane's noise is exact: flat-n and flat-b share the scene, the depth and the random draws, and their
   noise differs by a factor 10 in amplitude, so noise_n = (P_n - P_b) * 10 / 9 and noise_b = (P_n - P_b) / 9.
2. A known-right arm (the oracle): the per-frequency matched filter with the true transfer. Its signal part
   is the scene by construction (unbiased with the true H); its noise part is the planes' exact noise put
   through sum_k H_k n_k / sum_k H_k^2. Scored like every arm: the lane's stand-ins with one gain per band,
   and crisp rings with one gain per ring.
3. A linear blur of A0 (Gaussian, sigma 0.5 and 0.8 px): it adds no information. Scored the same two ways.
"""
import json
import pathlib
import re
import sys

import numpy as np

D = pathlib.Path(sys.argv[1])
OUT = sys.argv[2]
N, M, T = 512, 24, 448
BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, 0.48))
load = lambda n: np.fromfile(D / n, dtype='<f4').astype(np.float64).reshape(N, N)
meta = (D / 'meta.txt').read_text()
WID = {m.group(1): json.loads(m.group(2)) for m in re.finditer(r'^(\S+) widths (\[.*\])$', meta, re.M)}
KS = json.loads(re.search(r'^flat-n sub 0 .* k (\[.*\])$', meta, re.M).group(1))
DEP = 20.37


def blur5(a):
    k = np.array([1, 4, 6, 4, 1], float) / 16
    p = np.pad(a, 2, mode='edge')
    t = sum(k[j] * p[:, j:j + a.shape[1]] for j in range(5))
    return sum(k[j] * t[j:j + a.shape[0], :] for j in range(5))


def bands3(img):
    g = img.copy()
    out = []
    for passes in (1, 3, 9):
        n = g.copy()
        for _ in range(passes):
            n = blur5(n)
        out.append(g - n)
        g = n
    return out


def lane_err(est, truth):
    e, t = bands3(est), bands3(truth)
    res = []
    for b in (2, 1, 0):
        tt = (t[b][M:-M, M:-M] ** 2).sum()
        te = (t[b][M:-M, M:-M] * e[b][M:-M, M:-M]).sum()
        ee = (e[b][M:-M, M:-M] ** 2).sum()
        res.append(tt - te * te / ee)
    return np.array(res)


fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
FR = np.hypot(fy, fx)
EDG = np.arange(0.0, 0.5001, 0.02)
LAB = np.digitize(FR, EDG) - 1
NR = len(EDG) - 1
OK = (LAB >= 0) & (LAB < NR)
CEN = 0.5 * (EDG[:-1] + EDG[1:])
BOR = np.array([next((b for b, (lo, hi) in enumerate(BANDS) if lo <= f < hi), -1) for f in CEN])
WIN = np.outer(np.hanning(T), np.hanning(T))
ring = lambda x: np.bincount(LAB[OK], x[OK], NR)


def F(a):
    a = a[32:32 + T, 32:32 + T]
    return np.fft.fft2((a - a.mean()) * WIN)


def ring_err(est, truth):
    Fa, Ft = F(est), F(truth)
    tt, ee, te = ring(np.abs(Ft) ** 2), ring(np.abs(Fa) ** 2), ring((Fa * np.conj(Ft)).real)
    e = tt - te * te / ee
    return np.array([e[BOR == b].sum() for b in range(3)]), np.array([tt[BOR == b].sum() for b in range(3)])


def band_power(img):
    Fa = F(img)
    p = ring(np.abs(Fa) ** 2)
    return np.array([p[BOR == b].sum() for b in range(3)])


def gblur(img, s):
    f1y = np.fft.fftfreq(N)[:, None]
    f1x = np.fft.fftfreq(N)[None, :]
    H = np.exp(-2 * np.pi ** 2 * s * s * (f1y ** 2 + f1x ** 2))
    return np.fft.ifft2(np.fft.fft2(img) * H).real


def matched_noise(noises, widths):
    f1y = np.fft.fftfreq(N)[:, None]
    f1x = np.fft.fftfreq(N)[None, :]
    fr = np.hypot(f1y, f1x)
    t = np.log(np.maximum(fr, 1e-9) / 0.03) / np.log(0.48 / 0.03)
    s = np.array(widths)[np.clip(np.floor(t * 16), 0, 15).astype(int)]
    num = np.zeros((N, N), complex)
    den = np.zeros((N, N))
    for k, n in zip(KS, noises):
        H = np.exp(-(k - DEP) ** 2 / (2 * s * s))
        num += H * np.fft.fft2(n)
        den += H * H
    return np.fft.ifft2(num / den).real


res = {}
truth = load('flat-n-truth.f32')
assert np.array_equal(truth, load('flat-b-truth.f32'))
noise_n, noise_b = [], []
for j in range(len(KS)):
    pn, pb = load('flat-n-s0-plane%03d.f32' % j), load('flat-b-s0-plane%03d.f32' % j)
    noise_n.append((pn - pb) * 10.0 / 9.0)
    noise_b.append((pn - pb) / 9.0)
# 1. one plane's noise over signal in crisp bands (plane 20, 0.37 planes from focus)
sig = band_power(truth)
res['one_plane_noise_over_signal_crisp'] = (band_power(noise_n[20]) / sig).tolist()
res['one_plane_noise_over_signal_crisp_bias_alone'] = (band_power(noise_b[20]) / sig).tolist()
print('one plane noise/signal, crisp B1/B2/B3, butterfly-like:', ['%.2e' % x for x in res['one_plane_noise_over_signal_crisp']])
for v, nz in (('flat-n', noise_n), ('flat-b', noise_b)):
    a0 = load('%s-s0-a0.f32' % v)
    arms = {'oracle (matched, true H)': truth + matched_noise(nz, WID[v]),
            'A0 blurred 0.5 px': gblur(a0, 0.5), 'A0 blurred 0.8 px': gblur(a0, 0.8),
            'A8 p=1, gain': load('%s-s0-p1g.f32' % v), 'A8 p=1, no gain': load('%s-s0-p1n.f32' % v)}
    l0, r0 = lane_err(a0, truth), ring_err(a0, truth)[0]
    out = {'A0 error over signal, crisp rings': (r0 / ring_err(a0, truth)[1]).tolist()}
    print('\n%s: A0 error over signal, crisp rings, per-ring gain: %s' % (v, ['%.2e' % x for x in out['A0 error over signal, crisp rings']]))
    print('| arm | lane stand-ins, one gain per band | crisp rings, one gain per ring |')
    for name, est in arms.items():
        l, r = lane_err(est, truth) / l0, ring_err(est, truth)[0] / r0
        out[name] = {'lane': l.tolist(), 'ring': r.tolist()}
        print('| %s | %s | %s |' % (name, ' / '.join('%.2f' % x for x in l), ' / '.join('%.2f' % x for x in r)))
    res[v] = out
json.dump(res, open(OUT, 'w'), indent=1)
