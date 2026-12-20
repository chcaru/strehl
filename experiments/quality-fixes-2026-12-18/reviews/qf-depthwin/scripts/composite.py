"""qf-review-depthwin: an upper bound for a spatially targeted window (the root's question of 2026-12-19, 22:50).
Composites two linear masters by a mask: the windowed arm inside, today outside. NOT a product: the mask is made
offline (in two modes from the answer itself) and the seam is a feathered blend, not a fold.

    python -I composite.py cover <today> <arm> <glare.npz>         how much of the glare set lies near today's glints
    python -I composite.py make <today> <arm> <glare.npz> <mode> <out dir> [margin px] [feather px]

Modes (mask = where the arm is taken):
    all            every pixel (the arm's pixels under today's tags: separates the display baseline's white)
    glare          the glare set (pl.py gainset: void components of 1000 px or more) grown by `margin` px
    glare-nofused  as glare, less today's fused cells (largest channel over 1 in any pixel of a 16 px cell, grown
                   by one cell): fused or saturated places stay today's
    halo           from TODAY ONLY: pixels within `margin` px of today's glints (luma over 2), 1000 px or more
                   per component after growth; no knowledge of the arm
    halo-nofused   as halo, less today's fused cells
    all-nofused    every pixel but today's fused cells (the root's second bound, 2026-12-20)
    none           the empty mask (control: must equal today bit for bit)
The mask is feathered by a Gaussian of sigma `feather` px (0: hard) and clipped to [0, 1]. The output folder holds
a copy of today's master (all of today's tags, its DisplayBaseline included) whose pixels are overwritten in
place, plus copies of today's companion files; mask.npz records the mask.

How it fools: a mask made from the arm's voids passes line 10 by construction and leaves outside it the harms that
sit outside the glare set; the margin and feather hide a seam that a fold would have to make; today's tags keep
today's tone white in every arm, which the product would not.
"""
import pathlib
import shutil
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

CELL = 16


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def load_mask(p):
    z = np.load(p)
    shape = tuple(z['shape'])
    return np.unpackbits(z['mask'])[:shape[0] * shape[1]].reshape(shape).astype(bool)


def grow(mask, r):
    if r <= 0:
        return mask
    d = ndi.distance_transform_edt(~mask)
    return d <= r


def fused_cells(t):
    h, w, _ = t.shape
    hc, wc = h // CELL, w // CELL
    mx = np.zeros((hc, wc), bool)
    for y0 in range(0, hc * CELL, 512):
        y1 = min(y0 + 512, hc * CELL)
        blk = np.asarray(t[y0:y1, :wc * CELL, :3]).max(axis=2)
        mx[y0 // CELL:y1 // CELL] = (blk.reshape((y1 - y0) // CELL, CELL, wc, CELL) > 1.0).any(axis=(1, 3))
    mx = ndi.binary_dilation(mx, structure=np.ones((3, 3)))
    full = np.zeros((h, w), bool)
    full[:hc * CELL, :wc * CELL] = np.repeat(np.repeat(mx, CELL, 0), CELL, 1)
    return full


def glints(t):
    y = luma(np.asarray(t[..., :3]))
    return y > 2.0


def cmd_cover(pt, pa, gpath):
    t = tifffile.memmap(pt, mode='r')
    g = load_mask(gpath)
    gl = glints(t)
    d = ndi.distance_transform_edt(~gl)
    print('glare set %d px; today glints (luma over 2) %d px' % (g.sum(), gl.sum()))
    for r in (8, 16, 32, 48, 64, 96, 128, 192):
        near = d <= r
        print('  within %3d px of a glint: %.3f of the glare set; mask area %.4f of the frame' % (
            r, float((g & near).sum()) / g.sum(), float(near.mean())))
    lab, n = ndi.label(g, structure=np.ones((3, 3)))
    dmin = ndi.minimum(d, lab, np.arange(1, n + 1))
    sizes = ndi.sum(g, lab, np.arange(1, n + 1))
    for i in range(n):
        print('  component %d: %d px, nearest glint %.0f px' % (i + 1, sizes[i], dmin[i]))


def make_mask(t, mode, gpath, margin):
    h, w, _ = t.shape
    if mode == 'none':
        return np.zeros((h, w), bool)
    if mode == 'all':
        return np.ones((h, w), bool)
    if mode == 'all-nofused':
        return ~fused_cells(t)
    if mode.startswith('glare'):
        m = grow(load_mask(gpath), margin)
    elif mode.startswith('halo'):
        m = ndi.distance_transform_edt(~glints(t)) <= margin
        lab, n = ndi.label(m, structure=np.ones((3, 3)))
        sizes = ndi.sum(m, lab, np.arange(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes >= 1000
        m = keep[lab]
    else:
        raise SystemExit('unknown mode ' + mode)
    if mode.endswith('nofused'):
        m &= ~fused_cells(t)
    return m


def cmd_make(pt, pa, gpath, mode, out, margin, feather):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=False)
    src = pathlib.Path(pt).parent
    for f in src.iterdir():
        if f.is_file() and f.name not in ('stack.log',):
            shutil.copy2(f, out / f.name)
    t = tifffile.memmap(pt, mode='r')
    a = tifffile.memmap(pa, mode='r')
    m = make_mask(t, mode, gpath, margin)
    wgt = m.astype(np.float32)
    if feather > 0:
        wgt = np.clip(ndi.gaussian_filter(wgt, feather), 0.0, 1.0)
        wgt[m & (wgt > 0.999)] = 1.0
    np.savez_compressed(out / 'mask.npz', mask=np.packbits(m), shape=np.array(m.shape))
    o = tifffile.memmap(out / 'master.tiff', mode='r+')
    for y0 in range(0, t.shape[0], 512):
        y1 = min(y0 + 512, t.shape[0])
        tw = np.asarray(t[y0:y1], dtype=np.float32)
        aw = np.asarray(a[y0:y1], dtype=np.float32)
        k = wgt[y0:y1, :, None]
        blend = np.where(k >= 1.0, aw, np.where(k <= 0.0, tw, tw + k * (aw - tw)))
        o[y0:y1] = blend.astype(o.dtype)
    o.flush()
    del o
    print('%s: mode %s margin %d feather %d; hard mask %.4f of the frame, weight over 0 %.4f, mean weight %.4f' % (
        out, mode, margin, feather, float(m.mean()), float((wgt > 0).mean()), float(wgt.mean())))


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'cover':
        cmd_cover(*sys.argv[2:5])
    elif c == 'make':
        cmd_make(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6],
                 int(sys.argv[7]) if len(sys.argv) > 7 else 32, int(sys.argv[8]) if len(sys.argv) > 8 else 8)
