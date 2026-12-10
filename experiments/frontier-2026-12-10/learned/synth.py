"""Synthetic control: a known clean picture plus planted noise, through the same code as the real pairs.

  python synth.py make <master.tiff>      writes <scratch>/synth/{C,X,Y}.npy
  python synth.py make2 <master.tiff>     the same with the noise sd / sqrt 2, in <scratch>/synth2

Clean C: the given master reduced 3x by a box mean (its own noise falls to about a third, and the planted
noise is set well above it). X = C + n1, Y = C + n2: independent, signal dependent (made in "camera"
channels with variance G raw + R^2 and carried through a colour matrix), correlated between neighbours by a
[1 2 1] / 4 kernel in both directions, as a gather would leave it. Planted sd map saved as S.npy.
Then, with --block 512:  train.py, infer.py, dct.py, score.py --clean C.npy. What must hold:
  noise map / planted sd about 1; score.py's risk (from Y alone) = its TRUE risk (from C) for every estimator.
"""
import sys

import numpy as np

import lib

G, R = 4e-4, 3e-4
# a plausible camera-to-BT.709 matrix with white balance folded in: the planted noise is made in the
# "camera" channels (variance G raw + R^2, independent per channel) and carried through it, as a real
# master's is. The noise map's model (variance proportional to luminance + floor, scale per block) is NOT
# this model, so the control can fail.
CAM = np.array([[1.9, -0.7, -0.2], [-0.25, 1.55, -0.3], [0.05, -0.6, 1.55]], np.float32) * np.array([2.0, 1.0, 1.6], np.float32)


def corr_noise(rng, shape):
    n = rng.standard_normal(shape).astype(np.float32)
    k = np.array([0.25, 0.5, 0.25], np.float32)
    for ax in (0, 1):
        n = k[0] * np.roll(n, 1, ax) + k[1] * n + k[2] * np.roll(n, -1, ax)
    return n / n.std()


def make(path, scale=1.0, tag='', seed=11):
    a = lib.load(path)
    H, W = a.shape[0] // 3 * 3, a.shape[1] // 3 * 3
    c = a[:H, :W].reshape(H // 3, 3, W // 3, 3, 3).mean((1, 3))
    c = np.clip(c, -0.5, 20.0)
    raw = np.maximum(c @ np.linalg.inv(CAM).T, 0)
    sd_raw = (scale * np.sqrt(G * raw + R * R)).astype(np.float32)
    sd = np.sqrt((sd_raw ** 2) @ (CAM ** 2).T).astype(np.float32)
    rng = np.random.default_rng(seed)
    out = lib.SCRATCH / ('synth' + tag)
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / 'C.npy', c)
    np.save(out / 'S.npy', sd)
    for name in ('X', 'Y'):
        n = np.stack([corr_noise(rng, c.shape[:2]) for _ in range(3)], -1)
        np.save(out / (name + '.npy'), c + (sd_raw * n) @ CAM.T)
    print('wrote', out, c.shape)


def check_map():
    import torch
    out = lib.SCRATCH / 'synth'
    x, y = lib.to_t(np.load(out / 'X.npy')), lib.to_t(np.load(out / 'Y.npy'))
    k, r = lib.noise_model(x, y)
    print('level floor r = %.3g' % r)
    g = lib.mismatch(x, y, lib.noise_map(x, y, r=r))
    print('mismatch share of a pure-noise pair: %.4f %% (must be about 0)' % (100 * float((g > 0.02).float().mean())))
    s = lib.sd_from(x, k, r)
    sd = lib.to_t(np.load(out / 'S.npy'))
    r = (s / sd).cpu().numpy()
    print('noise map / planted sd: median %.3f, 5-95 %% %.3f..%.3f' % (np.median(r), *np.percentile(r[:, ::5, ::5], [5, 95])))


if __name__ == '__main__':
    if sys.argv[1] == 'make':
        make(sys.argv[2])
    elif sys.argv[1] == 'make2':
        # the same clean picture with the noise sd divided by sqrt 2 (a full stack against its halves)
        make(sys.argv[2], 2 ** -0.5, '2', 12)
    else:
        check_map()
