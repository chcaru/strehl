"""Review of step-thin: side-by-side crops of the lane's kept extracts, one display transform.

  python -I crop.py <out.png> <prefix> <roi> <cy> <cx> <size> <zoom> <tag> [<tag> ...]

(cy, cx): the crop's centre in the first tag's ROI coordinates. Each further tag is placed on the first by the
lane's affine placement (whole pixels; the fraction is under 0.5 px). Display: the stack's gain from the lane's
select.json (the whole's subject p99.5 luminance to 0.9, linear), then the sRGB curve, 8 bit; zoom by pixel
repetition (no resampling). Panels separated by 4 px of black. Each panel is at most 400 px wide. The crop's
origin in master pixels is appended to <out>.json.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from small_tiles import geom, load, rois  # noqa: E402
import tiles as TL  # noqa: E402

LANE = pathlib.Path('C:/strehl-scratch/impl/step-thin')


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def main(out, prefix, roi, cy, cx, size, zoom, tags):
    roi, cy, cx, size, zoom = int(roi), int(cy), int(cx), int(size), int(zoom)
    assert size * zoom <= 400
    g = json.loads((LANE / 'results' / prefix / 'select.json').read_text())['meta']['gain']
    R = load(tags[0], roi)
    y0, x0 = cy - size // 2, cx - size // 2
    panels, rec = [], dict(prefix=prefix, roi=roi, centre=[cy, cx], size=size, zoom=zoom, gain=g, panels={})
    ry, rx = rois(tags[0])[roi][:2]
    for t in tags:
        if t == tags[0]:
            iy = ix = 0
            img = R
        else:
            img = load(t, roi)
            gm = geom(R, img)
            sy, sx = TL.shift_at(gm, cy, cx)
            iy, ix = int(round(sy)), int(round(sx))
        c = img[y0 + iy:y0 + iy + size, x0 + ix:x0 + ix + size]
        d = (srgb(g * c) * 255 + 0.5).astype(np.uint8)
        if zoom > 1:
            d = d.repeat(zoom, 0).repeat(zoom, 1)
        panels.append(d)
        rec['panels'][t] = dict(origin_master_yx=[ry + y0 + iy, rx + x0 + ix])
    H = panels[0].shape[0]
    gap = np.zeros((H, 4, 3), np.uint8)
    row = panels[0]
    for p in panels[1:]:
        row = np.concatenate([row, gap, p], 1)
    Image.fromarray(row).save(out)
    pathlib.Path(out + '.json').write_text(json.dumps(rec, indent=1) + '\n')
    print('wrote', out, row.shape)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6], sys.argv[7], sys.argv[8:])
