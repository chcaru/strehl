"""D1 beyond holes: the photograph's changed pixels that were never holes, their patches, and native crops.

    python -I d1_beyond_holes.py <tag> <before dir> <after dir> <out dir> [result name] [crops]

<before dir>/<after dir> hold master.tiff and the photograph (default result.tiff). A "floor" pixel is a changed
pixel whose master luminance (BT.709 weights) is positive (the hole pixels, luminance <= 0, are excluded). Patches:
8-connected components of the floor mask; also of all changed pixels (holes and floor together), to say whether
floor pixels sit on the rims of filled holes. The crops: around the floor pixels of largest change (at most
[crops], default 3, at least 400 px apart), each 160 x 160 native pixels (no resampling), clipped to the frame:
`<tag>-<n>-x<X>-y<Y>-before.png`, `-after.png` (the same display transform for both: 16-bit sRGB codes / 257,
rounded, to 8 bits; the photograph is already sRGB-encoded, so nothing else is applied) and `-diff.png` (a map:
filled holes dark red, floor pixels grey scaled to the stack's largest floor change, unchanged black). Also the same changes in 8-bit codes (round(v / 257)), the unit of the d1 review.
Prints one JSON document.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage

tag, a, b, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4])
name = sys.argv[5] if len(sys.argv) > 5 else 'result.tiff'
ncrops = int(sys.argv[6]) if len(sys.argv) > 6 else 3
out.mkdir(parents=True, exist_ok=True)
m = tifffile.imread(a / 'master.tiff')[..., :3].astype(np.float32)
luma = np.float32(0.2126) * m[..., 0] + np.float32(0.7152) * m[..., 1] + np.float32(0.0722) * m[..., 2]
del m
ra = tifffile.imread(a / name)[..., :3]
rb = tifffile.imread(b / name)[..., :3]
changed = np.any(ra != rb, axis=-1)
floor = changed & (luma > 0)
d16 = np.abs(ra.astype(np.int32) - rb.astype(np.int32)).max(axis=-1)
e8a = np.rint(ra / 257.0).astype(np.int16)
e8b = np.rint(rb / 257.0).astype(np.int16)
d8 = np.abs(e8a - e8b).max(axis=-1)
rep = {'tag': tag, 'photograph': name, 'changed': int(changed.sum()), 'floor': int(floor.sum())}
fd = d16[floor]
rep['floor_16bit'] = {'max': int(fd.max()), 'median': int(np.median(fd)), 'over_32': int((fd > 32).sum())}
f8 = d8[floor]
rep['floor_8bit'] = {'changed': int((f8 > 0).sum()), 'max': int(f8.max()),
                     'histogram': {int(k): int(v) for k, v in zip(*np.unique(f8, return_counts=True))}}
h = changed & ~floor
h8 = d8[h]
rep['holes_8bit'] = {'count': int(h.sum()), 'changed_8bit': int((h8 > 0).sum())}
st = np.ones((3, 3), bool)
lab, n = ndimage.label(floor, structure=st)
sizes = np.bincount(lab.ravel())[1:]
rep['floor_patches'] = {'patches': int(n), 'isolated_pixels': int((sizes == 1).sum()),
                        'pixels_in_patches_of_2_or_more': int(sizes[sizes > 1].sum()),
                        'patches_of_2_or_more': int((sizes > 1).sum()), 'largest_patch': int(sizes.max())}
big = int(np.argmax(sizes)) + 1
ys, xs = np.nonzero(lab == big)
rep['floor_patches']['largest_patch_box'] = [int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())]
laball, nall = ndimage.label(changed, structure=st)
touch = np.unique(laball[floor])
holes_in = np.bincount(laball[h], minlength=nall + 1)
rep['floor_next_to_holes'] = {
    'floor_pixels_in_a_component_with_a_hole': int(np.isin(laball[floor], np.nonzero(holes_in)[0]).sum()),
    'floor_pixels_alone_with_no_hole': int(np.isin(laball[floor], np.nonzero(holes_in == 0)[0]).sum())}
# Crops around the floor pixels of largest change.
order = np.argsort(-d16[floor], kind='stable')
fy, fx = np.nonzero(floor)
picked = []
for i in order:
    y, x = int(fy[i]), int(fx[i])
    if all(abs(y - py) >= 400 or abs(x - px) >= 400 for py, px in picked):
        picked.append((y, x))
    if len(picked) == ncrops:
        break
H, W = changed.shape
crops = []
for k, (y, x) in enumerate(picked, 1):
    y0, x0 = max(0, min(H - 160, y - 80)), max(0, min(W - 160, x - 80))
    sl = (slice(y0, y0 + 160), slice(x0, x0 + 160))
    stem = '%s-%d-x%d-y%d' % (tag, k, x0, y0)
    Image.fromarray(np.clip(e8a[sl], 0, 255).astype(np.uint8)).save(out / (stem + '-before.png'))
    Image.fromarray(np.clip(e8b[sl], 0, 255).astype(np.uint8)).save(out / (stem + '-after.png'))
    # The difference as a map: a filled hole dark red (90, 0, 0); a floor pixel grey, its largest channel's
    # 16-bit change scaled so this stack's largest floor change is 255; unchanged black.
    diff = np.zeros((160, 160, 3), np.uint8)
    diff[h[sl]] = (90, 0, 0)
    g = np.rint(255.0 * d16[sl] / max(1, rep['floor_16bit']['max'])).clip(0, 255).astype(np.uint8)
    fm = floor[sl]
    diff[fm] = np.stack([g[fm]] * 3, axis=-1)
    Image.fromarray(diff).save(out / (stem + '-diff.png'))
    win = floor[sl]
    crops.append({'stem': stem, 'origin': [x0, y0], 'size': 160, 'pixel': [x, y],
                  'change_16bit': int(d16[y, x]), 'change_8bit': int(d8[y, x]),
                  'before_8bit': e8a[y, x].tolist(), 'after_8bit': e8b[y, x].tolist(),
                  'luma': float(luma[y, x]), 'floor_pixels_in_crop': int(win.sum()),
                  'holes_in_crop': int(h[sl].sum()), 'patch_size': int(sizes[lab[y, x] - 1]),
                  'neighbours_mean_8bit_before': e8a[max(0, y - 2):y + 3, max(0, x - 2):x + 3].reshape(-1, 3)
                  .mean(axis=0).round(1).tolist()})
rep['crops'] = crops
print(json.dumps(rep, indent=1))
