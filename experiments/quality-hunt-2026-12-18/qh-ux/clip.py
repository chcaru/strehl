"""qh-ux pass 2: what Develop's clip view and histogram can show on a keyed black ground.

python -I clip.py RUNDIR    (result.tiff: the engine's developed sRGB, equal to Develop's 100 % view at the
default recipe, measured by pix.py; result.depth.{json,tif}: subject = 32 px blocks under 90 % pure black)

Native: shares of pixels with any channel >= 254 (white mark rule) and all channels <= 1 (blue rule),
over the frame, the ground (cells without a peak) and the subject (cells with one). Mask: the same rules
on a 1024 px box mean taken in linear light (as the desktop's development of a reduced image), so the
native-scale clipping that survives into the mask can be counted. Histogram caption: share of luma
below 1 % (2.55 of 255) over the frame, as Develop prints it, against the subject alone.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

d = pathlib.Path(sys.argv[1])
img = tifffile.imread(sys.argv[2] if len(sys.argv) > 2 else str(d / 'result.tiff'))
img = img[..., :3]
v8 = ((img.astype(np.int64) + 128) // 257).astype(np.int16) if img.dtype == np.uint16 else img.astype(np.int16)
H, W = v8.shape[:2]
meta = json.loads((d / 'result.depth.json').read_text())
dep = tifffile.imread(str(d / meta['image']))
contrast = dep[1]
cy, cx = contrast.shape
# Subject mask at native scale: each depth cell covers the analysis area / cells.
ys = (np.arange(H) * cy // H).clip(0, cy - 1)
xs = (np.arange(W) * cx // W).clip(0, cx - 1)
blackpx = (v8 <= 1).all(axis=2)
B = 32
hb, wb = H // B, W // B
frac = blackpx[:hb * B, :wb * B].reshape(hb, B, wb, B).mean(axis=(1, 3))
ground_blocks = frac >= 0.9
subject = np.zeros((H, W), bool)
subject[:hb * B, :wb * B] = np.repeat(np.repeat(~ground_blocks, B, axis=0), B, axis=1)
white = (v8 >= 254).any(axis=2)
black = (v8 <= 1).all(axis=2)
out = {'run': d.name, 'size': [W, H], 'subject_share': round(float(subject.mean()), 4)}
out['native_white_frame'] = round(float(white.mean()), 6)
out['native_white_subject_px'] = int((white & subject).sum())
out['native_black_ground_share_of_ground'] = round(float(black[~subject].mean()), 4)
out['native_black_subject_share_of_subject'] = round(float(black[subject].mean()), 5)
# 1024 px mask from a linear box mean.
f = max(1, int(np.ceil(max(W, H) / 1024)))
h2, w2 = H // f, W // f
lin = (img[:h2 * f, :w2 * f].astype(np.float64) / 65535.0) if img.dtype == np.uint16 else img[:h2 * f, :w2 * f] / 255.0
lin = np.where(lin <= 0.04045, lin / 12.92, ((lin + 0.055) / 1.055) ** 2.4)
lin = lin.reshape(h2, f, w2, f, 3).mean(axis=(1, 3))
enc = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
m8 = np.round(enc * 255).astype(np.int16)
mw = (m8 >= 254).any(axis=2)
mb = (m8 <= 1).all(axis=2)
sub2 = subject[:h2 * f:f, :w2 * f:f]
out['mask_size'] = [w2, h2, 'factor', f]
out['mask_white_cells'] = int(mw.sum())
out['mask_white_native_px_equiv'] = int(mw.sum() * f * f)
out['mask_black_share_of_frame'] = round(float(mb.mean()), 4)
out['mask_black_on_subject_cells'] = int((mb & sub2).sum())
luma = 0.2126 * v8[..., 0] + 0.7152 * v8[..., 1] + 0.0722 * v8[..., 2]
out['caption_shadows_below_1pct_frame'] = round(float((luma < 2.55).mean()), 4)
out['shadows_below_1pct_subject_only'] = round(float((luma[subject] < 2.55).mean()), 4)
out['highlights_at_white_frame'] = round(float((luma >= 252.45).mean()), 5)
out['highlights_at_white_subject'] = round(float((luma[subject] >= 252.45).mean()), 5)
print(json.dumps(out))
