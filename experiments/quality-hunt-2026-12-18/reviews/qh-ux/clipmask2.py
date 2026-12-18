"""Second look, qh-ux-09: the clip mask as the code builds it.

`render_region_sdr8` (strehl-edit `image.rs:241-345`) does not average: for a 1024 px mask it develops
ONE master pixel per output cell, x = col * width / 1024 (nearest decimation). At the default recipe
the photograph `result.tiff` is that development pixel for pixel (the lane measured Develop at 100 %
against it), so the mask is result.tiff sampled at those positions.

python -I clipmask2.py RENDER_DIR [...]
Reports: native pixels with a channel >= 254; marked cells and their area (cell count x cell area) as
a share of the native count; clipped spots (8-connected groups of clipped pixels) and the share of
spots the mask shows at all, overall and for spots of 1-4, 5-30 and over 30 pixels.
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy.ndimage import label

for d in map(pathlib.Path, sys.argv[1:]):
    res = tifffile.imread(d / "result.tiff")
    h, w, _ = res.shape
    clip = ((res.astype(np.float32) / 257.0 + 0.5).astype(np.int32) >= 254).any(axis=2)
    del res
    native = int(clip.sum())
    scale = max(w, h) / 1024
    cw, ch = round(w / max(scale, 1)), round(h / max(scale, 1))
    xs = (np.arange(cw) * w // cw)
    ys = (np.arange(ch) * h // ch)
    sampled = np.zeros_like(clip)
    sampled[np.ix_(ys, xs)] = True
    marked = clip[np.ix_(ys, xs)]
    cells = int(marked.sum())
    lab, n = label(clip, structure=np.ones((3, 3), bool))
    sizes = np.bincount(lab.ravel())[1:]
    hit = np.zeros(n + 1, bool)
    hit[np.unique(lab[sampled & clip])] = True
    hit = hit[1:]
    def share(m):
        return f"{100 * hit[m].mean():.1f} % of {int(m.sum())}" if m.any() else "none"
    print(f"{d.name}: native {native}; mask {cw}x{ch}, {cells} cells marked, area {100 * cells * (w / cw) * (h / ch) / max(native, 1):.0f} % of native; "
          f"spots {n}: shown {share(sizes > 0)}; 1-4 px {share(sizes <= 4)}; 5-30 px {share((sizes > 4) & (sizes <= 30))}; "
          f"over 30 px {share(sizes > 30)}")
