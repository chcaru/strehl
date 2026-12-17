"""Small orientation previews of a linear master and its depth map (orientation only, not evidence).

    python -I preview.py <render dir> <out png prefix> [scale=8]

Writes <prefix>-master.png (luma, binned by `scale`, gamma 1/2.2, 99.5th percentile to white) and
<prefix>-depth.png (focus index coloured where contrast > 0, grey where filled) beside a text summary.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

d = pathlib.Path(sys.argv[1])
prefix = sys.argv[2]
scale = int(sys.argv[3]) if len(sys.argv) > 3 else 8
a = tifffile.imread(d / 'master.tiff')
print('master', a.shape, a.dtype)
y = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
h, w = y.shape
yb = y[:h // scale * scale, :w // scale * scale].reshape(h // scale, scale, w // scale, scale).mean((1, 3))
top = np.percentile(yb, 99.5)
img = np.clip(yb / top, 0, 1) ** (1 / 2.2)
Image.fromarray((img * 255).astype(np.uint8)).save(prefix + '-master.png')
dm = tifffile.imread(d / 'result.depth.tif')
meta = json.loads((d / 'result.depth.json').read_text())
print('depth', dm.shape, dm.dtype, 'cell plane px', meta['cell_plane_px'], 'plane/sensor', meta['plane_px_sensor_px'],
      'frames', len(meta['frames']))
focus, contrast = dm[0], dm[1]
n = len(meta['frames'])
rgb = np.zeros(focus.shape + (3,), np.uint8)
t = np.clip(focus / max(n - 1, 1), 0, 1)
rgb[..., 0] = (255 * t).astype(np.uint8)
rgb[..., 2] = (255 * (1 - t)).astype(np.uint8)
rgb[..., 1] = 60
rgb[contrast <= 0] = 90
Image.fromarray(rgb).save(prefix + '-depth.png')
c = contrast > 0
print('confident cells %.1f %%; focus index p5/p50/p95 over them %.1f / %.1f / %.1f of %d' % (
    100 * c.mean(), *np.percentile(focus[c], [5, 50, 95]), n))
print('cells within 1 index of either end: %.1f %% / %.1f %%' % (100 * (focus[c] < 1).mean(), 100 * (focus[c] > n - 2).mean()))
