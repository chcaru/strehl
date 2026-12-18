"""Third look: the step-34 noise cost where it shows most. Finds the 384 px window of the subject with the most
dark, smooth 16 px cells in the full (step 17) master, then writes (1) native crops full | step 34 even | step
34 odd from result.tiff (top byte, no other transform) and (2) the same place at the Web preset's scale
(long edge 2546 px of 9504: a 1434 px window reduced to 384 px by PIL's bicubic, which approximates the
preset's Mitchell; the preset's sharpening is not applied). Pinned arms are pixel-aligned with the full render.

Usage: python -I noisecrop.py <full dir> <even dir> <odd dir> <out prefix>
"""
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

full, ev, od, pre = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
M = tifffile.memmap(str(full / "master.tiff"))
g = np.asarray(M[::4, ::4, 1], dtype=np.float32)  # quarter-scale orientation only, for the search
C = 4  # 16 px cells at quarter scale
h, w = g.shape[0] // C, g.shape[1] // C
cell = g[: h * C, : w * C].reshape(h, C, w, C)
lvl = cell.mean(axis=(1, 3))
var = (ndi.gaussian_filter(g, 1) - ndi.gaussian_filter(g, 3))[: h * C, : w * C].reshape(h, C, w, C).var(axis=(1, 3))
subj = lvl > 4 * np.percentile(lvl, 10)
dark = subj & (lvl < np.percentile(lvl[subj], 30))
smooth = dark & (var / np.maximum(lvl, 1e-9) ** 2 < np.percentile((var / np.maximum(lvl, 1e-9) ** 2)[dark], 30))
k = np.ones((24, 24))
score = ndi.convolve(smooth.astype(float), k, mode="constant")
cy, cx = np.unravel_index(np.argmax(score), score.shape)
y, x = int(max(0, (cy - 12) * 16)), int(max(0, (cx - 12) * 16))
y, x = min(y, M.shape[0] - 1434), min(x, M.shape[1] - 1434)
print("window origin", y, x, "smooth dark cells in it", int(score[cy, cx]))
nat, web = [], []
for d in (full, ev, od):
    R = tifffile.imread(str(d / "result.tiff"))
    a = (np.asarray(R[y:y + 1434, x:x + 1434, :3]) >> 8).astype(np.uint8)
    oy = ox = (1434 - 384) // 2
    nat.append(a[oy:oy + 384, ox:ox + 384])
    web.append(np.asarray(Image.fromarray(a).resize((384, 384), Image.BICUBIC)))
gap = np.full((384, 4, 3), 255, np.uint8)
for name, ps in (("native", nat), ("web", web)):
    Image.fromarray(np.concatenate([ps[0], gap, ps[1], gap, ps[2]], axis=1)).save(f"{pre}-{name}.png")
print(f"native crop origin ({y + 525}, {x + 525}) 384 px; web view: window ({y}, {x}) 1434 px to 384 px")
