"""qf-review-depthwin: diagnostic variants of an author's window (qf-depthwin-window-v1), written to a new folder.

    python -I winvar.py <window dir> <out dir> coarse              levels 0 and 1 opened everywhere (coarse-only window)
    python -I winvar.py <window dir> <out dir> fine                levels 2 and coarser opened everywhere (fine-only)
    python -I winvar.py <window dir> <out dir> own0                every level takes level 0's interval (no footprint)
    python -I winvar.py <window dir> <out dir> fused <master.tiff> [grow]
                                                                   cells holding a fused pixel (largest channel over 1
                                                                   in today's master), grown by `grow` cells (default 1),
                                                                   opened at every level
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

OPEN_LO, OPEN_HI = -1.0e9, 1.0e9

src, dst, mode = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
doc = json.loads((src / 'window.json').read_text())
cw, ch = doc['cells']
L = doc['levels']
raw = np.fromfile(src / doc['data'], '<f4').reshape(L, 2, ch, cw).copy()
note = {}
if mode == 'coarse':
    for k in (0, 1):
        raw[k, 0], raw[k, 1] = OPEN_LO, OPEN_HI
elif mode == 'fine':
    for k in range(2, L):
        raw[k, 0], raw[k, 1] = OPEN_LO, OPEN_HI
elif mode == 'own0':
    for k in range(1, L):
        raw[k] = raw[0]
elif mode == 'fused':
    import tifffile
    m = tifffile.memmap(sys.argv[4], mode='r')
    grow = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    H, W = m.shape[:2]
    cell = 16  # master px per cell (8 plane px)
    fused = np.zeros((ch, cw), bool)
    for r in range(0, H, 512):
        a = np.asarray(m[r:r + 512]).astype(np.float32).max(-1) > 1.0
        h = a.shape[0] // cell * cell
        if h == 0:
            continue
        a = a[:h, :cw * cell].reshape(h // cell, cell, cw, cell).any(axis=(1, 3))
        fused[r // cell:r // cell + a.shape[0]] |= a
    if grow:
        fused = ndi.binary_dilation(fused, iterations=grow)
    for k in range(L):
        raw[k, 0][fused], raw[k, 1][fused] = OPEN_LO, OPEN_HI
    note = {'fused_cells': int(fused.sum()), 'share': float(fused.mean()), 'grow': grow, 'master': sys.argv[4]}
else:
    raise SystemExit('unknown mode ' + mode)
dst.mkdir(parents=True, exist_ok=True)
raw.astype('<f4').tofile(dst / doc['data'])
doc['variant'] = {'from': str(src), 'mode': mode, **note}
(dst / 'window.json').write_text(json.dumps(doc, indent=1))
print('variant', mode, 'written to', dst, note)
