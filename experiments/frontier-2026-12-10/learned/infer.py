"""Apply a trained network to one half (noise map from the pair) and save the picture.

  python infer.py <model.pt> --a A --b B --out Z.npy [--block N] [--raw] [--fallback F] [--noise-scale c]

Z = A + (1 - mismatch) (f(A, noise map) - A). B is used for the noise map and the mismatch mask only
(--raw: no guard). Prints milliseconds per megapixel.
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
    ap.add_argument('--raw', action='store_true', help='no mismatch guard')
    ap.add_argument('--apply-to', help='apply to this picture instead of A (noise model and mask still from the pair)')
    ap.add_argument('--fallback', help='picture kept where the halves disagree (default: the input)')
    ap.add_argument('--noise-scale', type=float, default=1.0, help='multiply the noise map (control)')
    a = ap.parse_args()
    if a.block:
        lib.BLOCK = a.block
    model, d = lib.load_model(a.model)
    A, B = lib.to_t(lib.load(a.a)), lib.to_t(lib.load(a.b))
    hd = lib.highpass_diff(A, B)
    k, r = lib.noise_model(A, B, d=hd)
    g = lib.mismatch(A, B, lib.noise_map(A, B, d=hd, r=r), d=hd, grow=lib.GUARD)
    del B, hd
    if a.apply_to:
        # another picture of the same scene (the full-stack master): the pair gives the noise scale and the mask
        A = lib.to_t(lib.load(a.apply_to))
    st = lib.smooth_sd(A, k, r)
    rho = lib.rho_of(A, k, r, st)
    st *= a.noise_scale
    del k
    torch.cuda.synchronize()
    t0 = time.time()
    z = lib.apply_net(model, A, st, rho)
    torch.cuda.synchronize()
    dt = time.time() - t0
    mp = A.shape[1] * A.shape[2] / 1e6
    print('applied %s to %.1f MP in %.2f s (%.1f ms/MP, float32)' % (d['kind'], mp, dt, 1000 * dt / mp))
    del st, rho
    if not a.raw:
        fb = lib.to_t(lib.load(a.fallback)) if a.fallback else A
        z = fb + (1 - g)[None] * (z - fb)      # the network acts only where the halves agree
    np.save(a.out, lib.to_n(z))
    print('wrote', a.out)


if __name__ == '__main__':
    main()
