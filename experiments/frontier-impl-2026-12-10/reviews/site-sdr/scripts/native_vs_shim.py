"""The site's tone map run by this PC's real ffmpeg on a single-extent copy of a Strehl HDR export, against
the lane's stand-in (libavif decode piped to ffmpeg) on the original file. Same filter chain as
tonemap_to_srgb at 7b211ee2 (imported from the old worktree). Reads only; prints the code differences.

  python native_vs_shim.py ORIGINAL ONE_EXTENT_COPY SHIM_CMD
"""
import io
import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\review-site-old\tools\photos')
import build_photos as old  # noqa: E402


def frame(ffmpeg, src):
    old.FFMPEG = ffmpeg
    return np.asarray(old.tonemap_to_srgb(__import__('pathlib').Path(src), 3200)).astype(np.int16)


orig, cured, shim = sys.argv[1:4]
a = frame('ffmpeg', cured)
b = frame(shim, orig)
d = np.abs(a - b)
print({'shape_native': a.shape, 'shape_shim': b.shape, 'mean_abs_code': float(d.mean()), 'max_abs_code': int(d.max()),
       'pct_differ': float(100 * (d.max(axis=2) > 0).mean())})
