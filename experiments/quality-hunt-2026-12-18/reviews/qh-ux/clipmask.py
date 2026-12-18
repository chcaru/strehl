"""Second look, qh-ux-09: how many of the native clipped pixels the 1024 px clip mask keeps, two ways.

python -I clipmask.py RENDER_DIR [RENDER_DIR ...]

The product's mask develops a box mean of the LINEAR master at 1024 px (`render_region_sdr8`), then
marks a cell white when any channel is 254 or more. The lane emulated it as a box mean of the
DEVELOPED photograph. Glints are far above white in the master, so a mean taken before developing can
still clip where a mean of clipped codes does not. Here:
  A: the lane's way, box mean of result.tiff (8-bit codes), rule >= 254.
  B: box mean of master.tiff, developed through a per-channel curve fitted from master to result.tiff
     on the same picture (median result code per log-spaced master bin), rule >= 254.
B ignores anything in the develop that mixes channels or acts locally (the gamut knee, the ground
key), so it is an emulation too; it shows the direction of the lane's error.
"""
import pathlib
import sys

import numpy as np
import tifffile

for d in map(pathlib.Path, sys.argv[1:]):
    res = tifffile.imread(d / "result.tiff")
    h, w, _ = res.shape
    code8 = res.astype(np.float32) / 257.0
    native = int((code8 >= 254).any(axis=2).sum())
    f = int(round(w / 1024))  # 9504 / 1024 = 9.28; 9 px cells, as near as whole cells go
    hh, ww = (h // f) * f, (w // f) * f
    a = code8[:hh, :ww].reshape(hh // f, f, ww // f, f, 3).mean(axis=(1, 3))
    cells_a = int((a >= 254).any(axis=2).sum())
    del a
    mas = tifffile.imread(d / "master.tiff")
    m = mas[:hh, :ww].reshape(hh // f, f, ww // f, f, 3).mean(axis=(1, 3))
    dev = np.empty_like(m)
    for c in range(3):
        x = mas[..., c].ravel()[::7]
        y = code8[..., c].ravel()[::7]
        ok = np.isfinite(x) & (x > 0)
        lx = np.log(x[ok])
        edges = np.linspace(np.percentile(lx, 0.01), lx.max(), 400)
        idx = np.digitize(lx, edges)
        med = np.array([np.median(y[ok][idx == i]) if np.any(idx == i) else np.nan for i in range(1, len(edges))])
        centres = 0.5 * (edges[1:] + edges[:-1])
        good = np.isfinite(med)
        curve = np.maximum.accumulate(med[good])
        dev[..., c] = np.interp(np.log(np.maximum(m[..., c], 1e-12)), centres[good], curve)
    cells_b = int((dev >= 254).any(axis=2).sum())
    del mas, m, dev
    px = f * f
    print(f"{d.name}: native pixels with a channel >= 254: {native}; cells of {f}x{f}: "
          f"A (mean of developed) {cells_a} cells = {100 * cells_a * px / max(native, 1):.1f} % of native; "
          f"B (developed mean of master) {cells_b} cells = {100 * cells_b * px / max(native, 1):.1f} %")
