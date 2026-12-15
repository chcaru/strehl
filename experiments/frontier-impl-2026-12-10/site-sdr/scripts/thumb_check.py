"""Lane site-sdr: how much light the site's resize loses at each size, against the same resize done in
linear light. An emulation, not Strehl's export: Strehl's SDR export (full size, libavif decode) is
decoded to display-linear, resized with Pillow's LANCZOS in 32-bit float per channel (one step, to the
site's size), and encoded to 8-bit sRGB. The site's new size (8-bit, sRGB-coded LANCZOS, through
3200 px) is set beside it.

Printed per photograph and size: mean light of the site's size over the linear-light one. A control
first: the linear-light resize keeps the full-size mean light (ratio near 1). Crops: site | linear,
at most 400 px, native.

  python thumb_check.py <rois.json>
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import picstats as ps  # noqa: E402
from measure_tiers import tier_path, S  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / 'pictures'
RES = pathlib.Path(__file__).resolve().parents[1] / 'results'


def linear_resize(ref, size):
    lin = ps.srgb_decode(ref).astype(np.float32)
    chans = [np.asarray(Image.fromarray(lin[..., k], mode='F').resize(size, Image.LANCZOS)) for k in range(3)]
    return np.round(ps.srgb_encode(np.stack(chans, -1).astype(np.float64)) * 255) / 255


rois = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
rows = []
for tag, roi in rois.items():
    ref = ps.read_exact(S / 'dev' / tag / 'sdr.avif')[0]
    full = ps.stats(ref)['light']
    row = {'tag': tag}
    for size in ('thumb', 'medium', 'large'):
        site = ps.read_8bit(tier_path('repo-new-p', 'pairs', tag, size)[0])
        lin = linear_resize(ref, (site.shape[1], site.shape[0]))
        a, b = ps.stats(site)['light'], ps.stats(lin)['light']
        row[size] = {'site_over_linear': a / b, 'linear_over_full': b / full}
        if size == 'thumb':
            s = min(400, site.shape[0])
            fx, fy = roi['crop']
            x = max(0, min(int(round(fx * site.shape[1] - s / 2)), site.shape[1] - s))
            y = max(0, min(int(round(fy * site.shape[0] - s / 2)), site.shape[0] - s))
            canvas = np.full((s, 2 * s + 6, 3), 90, np.uint8)
            canvas[:, :s] = np.round(site[y:y + s, x:x + s] * 255).astype(np.uint8)
            canvas[:, s + 6:] = np.round(lin[y:y + s, x:x + s] * 255).astype(np.uint8)
            name = f'{tag}-thumb-x{x}-y{y}-s{s}-site-vs-linear-light-resize.png'
            Image.fromarray(canvas).save(OUT / name)
            row['thumb']['crop'] = name
        print(tag, size, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in row[size].items()}, flush=True)
    rows.append(row)
(RES / 'linear-resize.json').write_text(json.dumps(rows, indent=1) + '\n', encoding='utf-8')
