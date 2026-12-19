"""Lane qf-veil: rule-57 pairs at native scale, one display for every panel.

    python -I pairs.py <out.png> <x> <y> <size> <label=master> [<label=master> ...] [--web]

Panels side by side, each the same master window (x, y, size x size master px), display (v - 0.00025) /
(1.1539 - 0.00025) on the linear master, sRGB curve (the review's transform for this picture). With --web, each
window is first reduced as the Web preset reduces the whole picture (long edge 9504 -> 2546, Lanczos as a stand-in
for the preset's Mitchell filter; the preset's sharpening is left out) and then shown 3x enlarged by pixel
repetition, so it can be seen.
"""
import sys

import numpy as np
import tifffile
from PIL import Image

out, x, y, s = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
web = '--web' in sys.argv
specs = [a for a in sys.argv[5:] if a != '--web']
panels = []
for spec in specs:
    lab, path = spec.split('=', 1)
    m = tifffile.memmap(path)
    c = np.asarray(m[y:y + s, x:x + s, :3], np.float64)
    v = np.clip((c - 0.00025) / (1.1539 - 0.00025), 0, 1)
    if web:
        k = 2546 / 9504
        n = max(1, int(round(s * k)))
        chans = [np.asarray(Image.fromarray(v[..., i].astype(np.float32), 'F').resize((n, n), Image.LANCZOS))
                 for i in range(3)]
        v = np.clip(np.stack(chans, -1), 0, 1)
        v = np.repeat(np.repeat(v, 3, 0), 3, 1)
    e = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    panels.append(e)
    panels.append(np.ones((e.shape[0], 6, 3)))
img = np.concatenate(panels[:-1], 1)
Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(out)
print(out, img.shape)
