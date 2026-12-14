"""Side-by-side crops of the review's own masters (box coordinates), one display transform.

  python -I crop2.py <out.png> <cy> <cx> <size> <zoom> <tag> [<tag> ...]

Display: gain = 0.9 / the first tag's p99.5 green over the box (linear), sRGB curve, 8 bit; zoom by pixel
repetition. Each further tag placed on the first by its robust affine (whole pixels). Panels <= 400 px.
Origins in master pixels (box origin from box.txt) go to <out>.json.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fulldepth import geom, load, OUT  # noqa: E402
import tiles as TL  # noqa: E402


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def main(out, cy, cx, size, zoom, tags):
    cy, cx, size, zoom = int(cy), int(cx), int(size), int(zoom)
    assert size * zoom <= 400
    R = load(tags[0])
    gain = float(0.9 / np.percentile(R[::8, ::8, 1].astype(np.float32), 99.5))
    if __import__('os').environ.get('REVIEW_GAIN'):
        gain = float(__import__('os').environ['REVIEW_GAIN'])
    by, bx = (int(v) for v in (OUT / tags[0] / 'box.txt').read_text().split(',')[:2])
    y0, x0 = cy - size // 2, cx - size // 2
    rec = dict(centre_box=[cy, cx], size=size, zoom=zoom, gain=gain, box_origin=[by, bx], panels={})
    panels = []
    for t in tags:
        img = R if t == tags[0] else load(t)
        iy = ix = 0
        if t != tags[0]:
            sy, sx = TL.shift_at(geom(R, img), cy, cx)
            iy, ix = int(round(sy)), int(round(sx))
        c = img[y0 + iy:y0 + iy + size, x0 + ix:x0 + ix + size].astype(np.float32)
        d = (srgb(gain * c) * 255 + 0.5).astype(np.uint8)
        if zoom > 1:
            d = d.repeat(zoom, 0).repeat(zoom, 1)
        panels.append(d)
        rec['panels'][t] = dict(origin_master_yx=[by + y0 + iy, bx + x0 + ix])
    gap = np.zeros((panels[0].shape[0], 4, 3), np.uint8)
    row = panels[0]
    for p in panels[1:]:
        row = np.concatenate([row, gap, p], 1)
    Image.fromarray(row).save(out)
    pathlib.Path(out + '.json').write_text(json.dumps(rec, indent=1) + '\n')
    print('wrote', out, row.shape, 'gain %.2f' % gain)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6:])
