# python crops.py <out.png> <x> <y> <size> <ref master.tiff> [label=master.tiff | label=cube.npy:frame[:dy:dx[:gain]] ...]
"""Native crops side by side under ONE display transform.

Every panel is scene-linear luminance (masters: 0.2126 R + 0.7152 G + 0.0722 B of the RGB32 float
master; RAW frames: the mosaic's sites minus black, 2x2 box-averaged then replicated back to 2x2 so
each panel stays at the master's pixel scale, then matched to the reference crop's median, or divided
by an explicit `gain`), scaled by ONE factor: the reference master's crop 99.5th percentile maps to 1.0,
then the sRGB curve, no resampling (each panel is the native crop). Crop origin (x, y) is in master
pixels; a RAW panel is cut at (x + dx, y + dy) (its placement against the master, measured
elsewhere). Prints each panel's percentiles so the transform is on the record.
"""
import json, sys
import numpy as np, tifffile
from PIL import Image, ImageDraw

out, x, y, S = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
L = np.array([0.2126, 0.7152, 0.0722], np.float32)


def master_crop(path, x, y):
    m = tifffile.memmap(path)
    return np.asarray(m[y:y + S, x:x + S, :3]).astype(np.float32) @ L


ref = master_crop(sys.argv[5], x, y)
scale = 1.0 / max(float(np.percentile(ref, 99.5)), 1e-9)
panels = []
for spec in sys.argv[6:]:
    label, src = spec.split('=', 1)
    if src.endswith('.tiff') or src.endswith('.tif'):
        a = master_crop(src, x, y)
    else:
        parts = src.split(':')
        cube = np.load(parts[0], mmap_mode='r')
        meta = json.loads(open(parts[0].replace('cube.npy', 'meta.json')).read())
        j = int(parts[1])
        dy = int(parts[2]) if len(parts) > 2 else 0
        dx = int(parts[3]) if len(parts) > 3 else 0
        gain = float(parts[4]) if len(parts) > 4 else 1.0
        yy, xx = y + dy, x + dx
        yy -= yy % 2
        xx -= xx % 2
        f = np.asarray(cube[j, yy:yy + S, xx:xx + S]).astype(np.float32) - meta['black'][0]
        b = f.reshape(S // 2, 2, S // 2, 2).mean((1, 3))
        a = np.repeat(np.repeat(b, 2, 0), 2, 1)
        # camera DN to the master's scale: the panel's median matched to the reference crop's median
        # (as opportunities-impl e14-witness.py), unless an explicit gain divides it
        a = a / gain if len(parts) > 4 else a * float(np.median(ref)) / max(float(np.median(a)), 1e-9)
    print(label, 'p50 %.5f p99.5 %.5f max %.4f' % (np.percentile(a, 50), np.percentile(a, 99.5), a.max()))
    v = np.clip(a * scale, 0, 1)
    v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    panels.append((label, (v * 255 + 0.5).astype(np.uint8)))
W = S * len(panels) + 4 * (len(panels) - 1)
img = Image.new('L', (W, S + 14), 0)
for i, (label, p) in enumerate(panels):
    img.paste(Image.fromarray(p), (i * (S + 4), 14))
    ImageDraw.Draw(img).text((i * (S + 4) + 2, 1), label, fill=255)
img.save(out)
print('origin', x, y, 'size', S, 'scale', scale)
