"""Fusion lane controls: a planted stack in the raw route's format.

  python synth.py <source raw name> <out name> [--tiles 12] [--noise 1.0] [--relief 2.0]

Scene: the real plane nearest focus of each source tile (mean of its two greens; its own noise becomes scene
texture). Planted, all known:
  through-focus transfer   H(f, j) = exp(-j^2 / 2 s(f)^2),  s(f) = 2.5 + 0.45 / (f + 0.05) planes
  depth                    D0 per tile (not an integer); odd tiles carry a tilt of +-relief planes across the crop
  placement                drift (0.03, -0.05) px per plane plus jitter 0.05 px rms per axis
  noise                    Gaussian, variance noise * (gain * DN + read^2), independent in the two replicas
Writes C:/strehl-scratch/frontier/fusion/raw/<out name>/{crops/<k>.npy, tiles-meta.json, planted.json}.
"""
import argparse
import json

import numpy as np

import core
import fz

ap = argparse.ArgumentParser()
ap.add_argument('src')
ap.add_argument('out')
ap.add_argument('--tiles', type=int, default=12)
ap.add_argument('--noise', type=float, default=1.0)
ap.add_argument('--relief', type=float, default=2.0)
ap.add_argument('--planes', type=int, default=41)
a = ap.parse_args()
rng = np.random.default_rng(5)

src = fz.SCR / 'raw' / a.src
meta = json.load(open(src / 'tiles-meta.json'))
planes_src = sorted(int(p.stem) for p in (src / 'crops').glob('[0-9]*.npy') if '.part' not in p.name)
out = fz.SCR / 'raw' / a.out
(out / 'crops').mkdir(parents=True, exist_ok=True)

C = fz.CROP
fy = np.fft.fftfreq(C)[:, None]
fx = np.fft.fftfreq(C)[None, :]
fr = np.hypot(fy, fx)


def s_of_f(f):
    return 2.5 + 0.45 / (f + 0.05)


SF = s_of_f(fr)
LGRID = np.arange(0, 20.01, 0.25)
subj = [t for t, m in enumerate(meta) if m['kind'] == 'subject'][:a.tiles]
K = list(range(a.planes))
stack = np.zeros((len(K), len(subj), C, C, 2), np.float32)
planted = []
drift = np.array([0.03, -0.05])
for n, t in enumerate(subj):
    kbest = min(planes_src, key=lambda k: abs(k - meta[t]['D']))
    arr = np.load(src / 'crops' / ('%04d.npy' % kbest), mmap_mode='r')
    scene = np.asarray(arr[t], float).mean(2)
    Fs = np.fft.fft2(scene)
    blurred = np.stack([np.fft.ifft2(Fs * np.exp(-q * q / (2 * SF * SF))).real for q in LGRID])
    D0 = len(K) / 2 + rng.uniform(-2.5, 2.5)
    tilt = a.relief * (1 if n % 4 == 1 else -1) if n % 2 == 1 else 0.0
    yy, xx = np.indices((C, C))
    Dmap = D0 + tilt * (xx - C / 2) / C
    jit = rng.normal(0, 0.05, (len(K), 2))
    shifts = []
    for i, k in enumerate(K):
        q = np.abs(k - Dmap) / 0.25
        q0 = np.clip(np.floor(q).astype(int), 0, len(LGRID) - 2)
        fq = np.clip(q - q0, 0, 1)
        img = (1 - fq) * blurred[q0, yy, xx] + fq * blurred[q0 + 1, yy, xx]
        sh = drift * (k - D0) + jit[i]
        img = fz.shift_img(img, sh[0], sh[1])
        shifts.append([float(sh[0]), float(sh[1])])
        var = a.noise * (core.GAIN_DN_PER_E * np.maximum(img, 0) + core.READ_DN ** 2)
        for r in range(2):
            stack[i, n, :, :, r] = img + rng.standard_normal((C, C)) * np.sqrt(var)
    planted.append(dict(tile=n, source_tile=t, D0=float(D0), tilt=float(tilt), shifts=shifts, level=float(scene[64:320, 64:320].mean())))
    print('tile', n, 'from', t, 'D0 %.2f tilt %.1f' % (D0, tilt), flush=True)
for i, k in enumerate(K):
    np.save(out / 'crops' / ('%04d.npy' % k), stack[i])
json.dump([dict(kind='subject', **p) for p in planted], open(out / 'tiles-meta.json', 'w'))
json.dump(dict(noise=a.noise, relief=a.relief, drift=drift.tolist(), jitter=0.05, s_ring=s_of_f(fz.RING_F).tolist(), tiles=planted),
          open(out / 'planted.json', 'w'), indent=1)
print('planted s per ring', np.round(s_of_f(fz.RING_F), 2))
