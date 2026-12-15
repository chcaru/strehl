"""Lane site-sdr: the new medium size (1600 px) against Strehl's own Web-size SDR renditions of the same
edits at 1600 px (site-sdr-export.rs: Mitchell in linear light, with and without the Web preset's
output sharpening).

The site resizes the 8-bit decode of the full-size SDR export with Pillow's LANCZOS, in sRGB-coded
values, to 3200 px, and then the 3200 px frame to 1600 px (build_photos.py, source_frame and
encode_avif), before an AVIF encode at quality 80.

Per region (normalised centre, a square of `side` px at 1600):
- light: mean display-linear luminance;
- peak: the 99.5th percentile of display-linear luminance (glints);
- detail: mean squared Laplacian of sRGB-coded luminance. A flat ground region is measured first
  (it must read near nothing), and a blurred copy of the site's crop (Gaussian sigma 1 px) must read
  lower. Detail can be fooled by noise and by sharpening halos; it is not a quality score.
The crops: site new medium | Strehl Web 1600 without sharpening | Strehl Web 1600 (owner's preset),
6 grey pixels apart, native, the sRGB codes as decoded (16-bit TIFFs rounded to 8 bits).

  python resize_check.py <rois.json>
"""
import json
import pathlib
import sys

import numpy as np
import scipy.ndimage as ndi
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import picstats as ps  # noqa: E402
from measure_tiers import tier_path, S  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / 'pictures'
RES = pathlib.Path(__file__).resolve().parents[1] / 'results'


def region(img, fx, fy, side):
    x = int(round(fx * img.shape[1] - side / 2))
    y = int(round(fy * img.shape[0] - side / 2))
    x, y = max(0, min(x, img.shape[1] - side)), max(0, min(y, img.shape[0] - side))
    return img[y:y + side, x:x + side], x, y


def measures(c):
    lin = ps.srgb_decode(c)
    y = lin @ ps.W709
    coded = c @ ps.W709
    lap = ndi.laplace(coded)[1:-1, 1:-1]
    return {'light': float(y.mean()), 'peak': float(np.percentile(y, 99.5)), 'detail': float((lap ** 2).mean())}


def main():
    rois = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
    rows = []
    for tag, roi in rois.items():
        site = ps.read_8bit(tier_path('repo-new-p', 'pairs', tag, 'medium')[0])
        plain = ps.read_exact(S / 'dev' / tag / 'web1600-plain.tiff')[0]
        sharp = ps.read_exact(S / 'dev' / tag / 'web1600-sharp.tiff')[0]
        row = {'tag': tag, 'shapes': [list(site.shape), list(plain.shape), list(sharp.shape)],
               'whole_light_site_over_plain': float(ps.stats(site)['light'] / ps.stats(plain)['light'])}
        for name in ('ground', 'hairs', 'glints'):
            fx, fy = roi[name]
            side = 64 if name == 'ground' else 400
            crops = [region(img, fx, fy, side) for img in (site, plain, sharp)]
            m = [measures(c[0]) for c in crops]
            row[name] = {'origin_site': crops[0][1:], 'origin_strehl': crops[1][1:], 'side': side,
                         'site': m[0], 'strehl_plain': m[1], 'strehl_sharp': m[2]}
            if name != 'ground':
                blurred = np.stack([ndi.gaussian_filter(crops[0][0][..., k], 1.0) for k in range(3)], -1)
                row[name]['site_blurred_control'] = measures(blurred)
                canvas = np.full((side, 3 * side + 12, 3), 90, np.uint8)
                for i, c in enumerate(crops):
                    canvas[:, i * (side + 6):i * (side + 6) + side] = np.round(c[0] * 255).astype(np.uint8)
                x, y = crops[0][1:]
                fname = f'{tag}-medium-{name}-x{x}-y{y}-s{side}-site-vs-strehl-plain-vs-strehl-web.png'
                Image.fromarray(canvas).save(OUT / fname)
                row[name]['crop'] = fname
            print(tag, name, {k: {kk: round(vv, 5) for kk, vv in v.items()} for k, v in
                              (('site', m[0]), ('plain', m[1]), ('sharp', m[2]))}, flush=True)
        rows.append(row)
    (RES / 'resize.json').write_text(json.dumps(rows, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
