"""qh-ux: does the subject run past the first or last plane? Read-only over render depth maps.

python -I ends.py RUNDIR [RUNDIR ...]

For each render folder with result.partial.depth.{json,tif} (schema strehl-depth-map-v1: page 0 the
fractional focus index into the placed frames, page 1 the peak's contrast, 0 where filled), counts the
measured cells (contrast > 0) whose focus index lies in the first or last plane (index < 1 or > N - 2),
and their share of all measured cells; also the share among the strongest-contrast quarter of cells,
so a few noisy ground cells cannot carry the reading. Prints one TSV row per render. Writes nothing.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

print('run\tplanes\tmeasured_cells\tnear_first\tnear_last\tshare_first\tshare_last'
      '\tstrong_share_first\tstrong_share_last\tfocus_min\tfocus_max')
for arg in sys.argv[1:]:
    d = pathlib.Path(arg)
    j = d / 'result.partial.depth.json'
    if not j.exists():
        continue
    meta = json.loads(j.read_text())
    n = int(meta.get('placed_frames') or len(meta['frames']))
    a = tifffile.imread(str(d / meta['image']))
    focus, contrast = a[0].astype(np.float64), a[1].astype(np.float64)
    m = contrast > 0
    k = int(m.sum())
    if k == 0:
        continue
    f = focus[m]
    c = contrast[m]
    first = f < 1.0
    last = f > n - 2.0
    strong = c >= np.quantile(c, 0.75)
    print('%s\t%d\t%d\t%d\t%d\t%.4f\t%.4f\t%.4f\t%.4f\t%.2f\t%.2f' % (
        d.name, n, k, first.sum(), last.sum(), first.mean(), last.mean(),
        (first & strong).sum() / strong.sum(), (last & strong).sum() / strong.sum(), f.min(), f.max()))
