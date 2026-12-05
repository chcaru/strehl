"""Render a surface dump (<STREHL_FUSION_DUMP>.surface: [3, ch, cw] f32 depth, uncertainty, ground) as a PNG.

usage: surfmap.py <dump.surface> <cw> <ch> <frames> <out.png>
Left: depth (dark near frame 0, bright at the last frame); ground cells blue.
Right: uncertainty (black 0, white 12 frames).
"""
import sys

import numpy as np
from PIL import Image

path, cw, ch, frames, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
a = np.fromfile(path, dtype=np.float32).reshape(3, ch, cw)
d, u, g = a
print(f"depth min {d.min():.1f} max {d.max():.1f}; uncertainty 0: {np.mean(u == 0) * 100:.1f} %, "
      f"median {np.median(u):.1f}; ground {g.mean() * 100:.1f} %")
dep = np.stack([d / max(frames - 1, 1)] * 3, axis=-1)
dep[g > 0.5] = (0.1, 0.2, 0.9)
unc = np.stack([np.clip(u / 12.0, 0, 1)] * 3, axis=-1)
img = np.concatenate([dep, np.ones((ch, 4, 3)), unc], axis=1)
Image.fromarray((img * 255).astype(np.uint8)).save(out)
