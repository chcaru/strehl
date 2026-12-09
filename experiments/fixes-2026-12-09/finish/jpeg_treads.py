"""JPEG export (q100, sRGB) without and with STREHL_DITHER=tpdf: treads in smooth areas.
python jpeg_treads.py <out.json> <dump-dir> <export-dir> <x0> <y0> <size>
Smooth mask from the dump's disp.f32 on the export's crop (banding_fix.py's rule); treads of the
decoded JPEG's green (PIL) along every 8th row and column.
"""
import sys, json, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from banding_fix import treads  # noqa: E402 (module guards its CLI below)
out, d, e = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
x0, y0, n = int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
m = json.loads((d / 'meta.json').read_text()); W, H = m['width'], m['height']
g = np.asarray(np.memmap(d / 'disp.f32', np.float32, mode='r').reshape(H, W, 3)[y0:y0 + n, x0:x0 + n, 1]) * 255
sm = ndi.gaussian_filter(g, 3)
mask = (np.hypot(*np.gradient(sm)) < 0.5) & (np.sqrt(np.maximum(ndi.uniform_filter((g - ndi.gaussian_filter(g, 1.5)) ** 2, 15), 0)) < 0.5) & (sm > 2.0)
res = {'crop': [x0, y0, n], 'smooth_frac': float(mask.mean())}
for arm in ['off', 'on']:
    j = np.asarray(Image.open(e / f'jpeg-{arm}.jpg').convert('RGB'))[..., 1]
    res[arm] = {'rows': treads(j, mask), 'cols': treads(j.T, mask.T)}
print(json.dumps(res)); pathlib.Path(out).write_text(json.dumps(res, indent=1))
