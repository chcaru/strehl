"""Apply a trained network to one half (noise map from the pair) and save the picture.

  python infer.py <model.pt> --a A --b B --out Z.npy [--block N] [--time]

Z = A + (1 - mismatch) (f(A, noise map) - A). B is used for the noise map and the mismatch mask only
(--raw: no guard). --time prints milliseconds per megapixel
(float32, and half precision for comparison of speed only).
"""
import argparse
import time

import numpy as np
import torch

import lib

torch.backends.cudnn.allow_tf32 = False
torch.backends.cuda.matmul.allow_tf32 = False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('--a', required=True)
    ap.add_argument('--b', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--block', type=int)
    ap.add_argument('--time', action='store_true')
    ap.add_argument('--raw', action='store_true', help='no mismatch guard')
    a = ap.parse_args()
    if a.block:
        lib.BLOCK = a.block
    model, d = lib.load_model(a.model)
    A, B = lib.to_t(lib.load(a.a)), lib.to_t(lib.load(a.b))
    d = lib.highpass_diff(A, B)
    s = lib.noise_map(A, B, d=d)
    g = lib.mismatch(A, B, s, d=d)
    del B, d
    torch.cuda.synchronize()
    t0 = time.time()
    z = lib.apply_net(model, A, s, half=False)
    torch.cuda.synchronize()
    dt = time.time() - t0
    mp = A.shape[1] * A.shape[2] / 1e6
    print('applied %s to %.1f MP in %.2f s (%.1f ms/MP, float32)' % (d['kind'], mp, dt, 1000 * dt / mp))
    if a.time:
        t0 = time.time()
        zh = lib.apply_net(model, A, s, half=True)
        torch.cuda.synchronize()
        dt = time.time() - t0
        err = ((zh - z) / s).pow(2).mean().sqrt().item()
        print('half precision: %.1f ms/MP; rms difference from float32 %.3f noise sd' % (1000 * dt / mp, err))
    if not a.raw:
        z = A + (1 - g)[None] * (z - A)        # the network acts only where the halves agree
    np.save(a.out, lib.to_n(z))
    print('wrote', a.out)


if __name__ == '__main__':
    main()
