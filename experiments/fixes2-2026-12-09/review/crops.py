"""Review lane (fix2-review-2026-12-09): native 400 px crops of the E1 linear masters, one display
transform: arm B divided by the measured B/A level (4.028, hf_compare.json), then each crop
x / white with white = arm A main's 99.5th percentile of green in that crop, gamma 1/2.2, 8 bit.
Side by side with 6 px white gaps: A off, A main, B off, B main.

  python crops.py <out dir> <dest dir>
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

out, dest = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
dest.mkdir(parents=True, exist_ok=True)
SCALE = {'e1a-off': 1.0, 'e1a-main': 1.0, 'e1b-off': 1 / 4.028, 'e1b-main': 1 / 4.028}
BOXES = {'ridges': (2400, 2400), 'razor-edge': (5950, 2800), 'pla': (5200, 2400), 'right': (8000, 3000),
         'corner': (300, 300)}
S = 400
masters = {t: tifffile.memmap(out / t / 'master.tiff') for t in SCALE}
for name, (x, y) in BOXES.items():
    crops = {t: np.asarray(m[y:y + S, x:x + S, :], dtype=np.float64) * SCALE[t] for t, m in masters.items()}
    white = np.percentile(crops['e1a-main'][..., 1], 99.5)
    panels = []
    for t in SCALE:
        v = np.clip(crops[t] / white, 0, 1) ** (1 / 2.2)
        panels.append((v * 255 + 0.5).astype(np.uint8))
        gap = np.full((S, 6, 3), 255, np.uint8)
        panels.append(gap)
    Image.fromarray(np.concatenate(panels[:-1], axis=1)).save(dest / f'e1-{name}-x{x}-y{y}-a-off-a-main-b-off-b-main.png')
    print(name, 'white', white)
