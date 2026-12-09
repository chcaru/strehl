"""Owner-facing crops of the render arms: result.tiff (16-bit sRGB) >> 8, native, no resampling, the
same boxes as e1m1's M1 crops; plus the sRGB chroma rms in the bevel band of each (ln R/G, ln B/G of the
sRGB-encoded values smoothed at sigma 2, mask mean removed) to read what the gamut knee and the
tone do after the master.

  python crops.py <outdir> <arm> [<arm> ...]
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rzlib  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/sw/fix2-razor/out')
BOXES = {'razor-edge': (5950, 2800), 'razor-edge-low': (7280, 5200)}   # (x, y) of e1m1's crops
SIZE = 400

dst = pathlib.Path(sys.argv[1])
dst.mkdir(parents=True, exist_ok=True)
meta = {'transform': 'result.tiff 16-bit sRGB >> 8, native, no resampling', 'size': SIZE, 'crops': []}
for arm in sys.argv[2:]:
    mm = tifffile.memmap(str(OUT / arm / 'result.tiff'))
    for name, (x, y) in BOXES.items():
        c = np.asarray(mm[y:y + SIZE, x:x + SIZE])
        f = dst / ('m1-%s-%s-x%d-y%d-%dpx.png' % (arm.replace('m1-', ''), name, x, y, SIZE))
        Image.fromarray((c >> 8).astype(np.uint8)).save(f)
        mask = rzlib.bevel_mask((SIZE, SIZE), y, x, crop=0)
        mask[:16] = mask[-16:] = False
        mask[:, :16] = mask[:, -16:] = False
        s = [ndimage.gaussian_filter(np.maximum(c[..., i].astype(np.float64), 64.0), 2.0) for i in range(3)]
        a, b = np.log(s[0] / s[1]), np.log(s[2] / s[1])
        ch = (a - a[mask].mean(), b - b[mask].mean())
        rms = rzlib.chroma_rms(ch, mask)
        sat = np.maximum(np.maximum(c[..., 0], c[..., 1]), c[..., 2]).astype(float)
        mn = np.minimum(np.minimum(c[..., 0], c[..., 1]), c[..., 2]).astype(float)
        satur = float(np.median(((sat - mn) / np.maximum(sat, 1))[mask]))
        meta['crops'].append({'arm': arm, 'box': name, 'x': x, 'y': y, 'file': f.name, 'srgb_chroma_rms_s2': rms,
                              'median_hsv_saturation': satur})
        print('%-16s %-15s sRGB chroma rms %.3f  median HSV saturation %.3f  %s' % (arm, name, rms, satur, f.name))
(dst / 'm1-arm-crops.json').write_text(json.dumps(meta, indent=1))
