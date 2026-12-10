"""Prototype: a subject-matted, mode-aware local tone operator ("relief") on a placed linear master.

The idea in one line: out_log = pivot_out + c * (B - pivot_in) + (l - B), where l is a pixel's log2
luminance and B(x, l) its *base*: the typical log luminance of the subject's pixels near x whose level is
near l (a bilateral grid over position and level, built from subject pixels only). Fine detail (l - B)
keeps unit contrast; the large-scale range and the gap between glints and body are compressed by c; the
body's level is moved to a chosen target; the ground stays out of the statistics and is keyed to black by
the product's own key afterwards.

Grid: cells of S native px, levels every DZ stops from Z0 to Z1. Per node: sum of weights and of weight*l
over the subject's pixels (weight = the key's matte). The grid is blurred with a Gaussian of sigma_s px in
space and sigma_r stops in level; a prior of weight KAPPA pulls an empty node's base to its own level, so
a level nobody holds passes unchanged (slope 1). The tone curve of every cell, out(l), is then forced to
rise by at least MIN_SLOPE stop per stop (no tone reversal between a body and its glints).

`build(master, matte_fn)` returns the lattice of output-minus-input EV per node (the same kind of object
the product's Adaptive treatment stores); `apply(lattice, placed_rgb, x0, y0)` slices it trilinearly.
"""
import numpy as np
from scipy import ndimage as ndi

import rl

Z0, Z1, DZ = -13.0, 6.0, 0.5
NZ = int(round((Z1 - Z0) / DZ)) + 1
EPS = 2.0 ** Z0


def logl(p):
    return np.log2(np.maximum(rl.luma(p), EPS))


def build(master, matte_at, S=48, sigma_s=160.0, sigma_r=1.25, kappa=0.02, c=0.55, target=0.10, min_slope=0.35,
          pivot_pct=50.0, lift_max=None, verbose=True):
    """-> dict(ev (gy, gx, NZ), S, params, pivot_in, pivot_out). matte_at(y0, y1) -> matte rows (float 0..1)."""
    gy, gx = -(-master.H // S), -(-master.W // S)
    wsum = np.zeros((gy, gx, NZ), np.float64)
    lsum = np.zeros((gy, gx, NZ), np.float64)
    hist = np.zeros(NZ * 8, np.float64)
    for y0 in range(0, master.H, S * 8):
        y1 = min(master.H, y0 + S * 8)
        p = master.place(np.asarray(master.px[y0:y1], np.float32))
        l = logl(p)
        m = matte_at(y0, y1).astype(np.float32)
        z = np.clip((l - Z0) / DZ, 0, NZ - 1 - 1e-4)
        iz = z.astype(np.int32)
        tz = (z - iz).astype(np.float32)
        yy = (np.arange(y0, y1) // S)[:, None] * np.ones((1, master.W), np.int64)
        xx = (np.arange(master.W) // S)[None, :] * np.ones((y1 - y0, 1), np.int64)
        base = (yy * gx + xx) * NZ
        n = gy * gx * NZ
        for dz, w in ((0, (1 - tz) * m), (1, tz * m)):
            idx = (base + iz + dz).ravel()
            wsum += np.bincount(idx, weights=w.ravel(), minlength=n).reshape(gy, gx, NZ)
            lsum += np.bincount(idx, weights=(w * l).ravel(), minlength=n).reshape(gy, gx, NZ)
        hist += np.bincount(np.clip(((l - Z0) / DZ * 8).astype(np.int64), 0, NZ * 8 - 1).ravel(), weights=m.ravel(), minlength=NZ * 8)
    # the subject's body level: a percentile of its log luminance
    cdf = np.cumsum(hist) / hist.sum()
    pivot_in = Z0 + (np.searchsorted(cdf, pivot_pct / 100.0) + 0.5) * DZ / 8
    pivot_out = float(np.log2(target))
    sig = (sigma_s / S, sigma_s / S, sigma_r / DZ)
    wb = ndi.gaussian_filter(wsum, sig, mode='nearest')
    lb = ndi.gaussian_filter(lsum, sig, mode='nearest')
    levels = Z0 + DZ * np.arange(NZ)
    # prior: kappa of the densest node's weight, at the node's own level
    k = kappa * np.percentile(wb.sum(-1), 90) / NZ * 8
    B = (lb + k * levels[None, None, :]) / (wb + k)
    out = pivot_out + c * (B - pivot_in) + (levels[None, None, :] - B)
    if lift_max is not None:
        out = np.minimum(out, levels[None, None, :] + lift_max)
    # monotone with a least slope, anchored at the cell's most populated level
    anchor = np.argmax(wb, -1)
    step = min_slope * DZ
    fixed = out.copy()
    for z in range(1, NZ):
        up = z > anchor
        fixed[..., z] = np.where(up, np.maximum(fixed[..., z], fixed[..., z - 1] + step), fixed[..., z])
    for z in range(NZ - 2, -1, -1):
        dn = z < anchor
        fixed[..., z] = np.where(dn, np.minimum(fixed[..., z], fixed[..., z + 1] - step), fixed[..., z])
    ev = (fixed - levels[None, None, :]).astype(np.float32)
    if verbose:
        print('relief lattice %dx%dx%d, pivot_in %.2f (%.4f) -> %.2f (%.3f), c %.2f, EV range %.2f..%.2f, changed by the slope guard: %.3f of nodes'
              % (gx, gy, NZ, pivot_in, 2 ** pivot_in, pivot_out, target, c, ev.min(), ev.max(), float((np.abs(fixed - out) > 1e-4).mean())))
    return {'ev': ev, 'B': B.astype(np.float32), 'w': wb.astype(np.float32), 'S': S, 'pivot_in': float(pivot_in), 'pivot_out': pivot_out, 'c': c}


def slice_ev(lat, l, x0, y0, field='ev', scale=1):
    """Trilinear slice of the lattice at native pixel coordinates (x0.., y0..) and log luminance l.
    `scale`: the samples are a reduction by this factor (sample i sits at native (i + 0.5) * scale)."""
    S = lat['S']
    h, w = l.shape
    gyc = (y0 + (np.arange(h) + 0.5) * scale) / S - 0.5
    gxc = (x0 + (np.arange(w) + 0.5) * scale) / S - 0.5
    Y, X = np.meshgrid(gyc, gxc, indexing='ij')
    Z = np.clip((l - Z0) / DZ, 0, NZ - 1)
    return ndi.map_coordinates(lat[field], [Y, X, Z], order=1, mode='nearest')


def apply(lat, p, x0=0, y0=0, amount=1.0, scale=1):
    """Placed linear RGB -> placed linear RGB after the local operator (one gain per pixel)."""
    l = logl(p)
    ev = slice_ev(lat, l, x0, y0, scale=scale) * amount
    return p * np.exp2(ev)[..., None].astype(np.float32)


def global_curve(p, pivot_in, pivot_out, c):
    """The same range compression with no locality: out_log = pivot_out + c (l - pivot_in). Detail is scaled by c."""
    l = logl(p)
    ev = pivot_out + c * (l - pivot_in) - l
    return p * np.exp2(ev)[..., None].astype(np.float32)


def gain_only(p, pivot_in, pivot_out):
    """Exposure alone: the body's level to the target, nothing compressed."""
    return p * np.float32(2.0 ** (pivot_out - pivot_in))
