"""Lane restore-bright: side-by-side native crops for the owner, and an overview marking the places.

  python sbs.py <outdir> <places.json> <A tag> <B tag>

For each place: the crop of SIZE px about the place's centre (B5's grid) in each render, cut at that render's own
fitted affine shift rounded to whole pixels (tiles/<tag>.geom.json, as the pair's crops.py), divided per channel by the
render's exposure scale against B5, then ONE display transform for both sides: value * gain / WHITE, clipped to
[0, 1], gamma 1/2.2, 8-bit. No resampling. A on the left, B on the right, a 4 px black gap, the letters drawn in the top
left corner of each side. The dark place is shown at gain 4 (both sides), the others at gain 1. Writes
<n>-<place>.png, <place>.json (origins, sizes, scales, gain) and overview.png (B5 binned 8 x 8, the places boxed, numbered
1, 2, 3 in the order detail, dark, glints).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

SCR = pathlib.Path('C:/strehl-scratch/impl/restore-bright')
WHITE = 0.12
SIZE = 384
GAINS = {'detail': 1.0, 'dark': 4.0, 'glints': 1.0}
ORDER = ['detail', 'dark', 'glints']


def shift_at(g, y, x):
    p = np.array([1.0, y, x])
    return float(p @ g['cy']), float(p @ g['cx'])


def font(size):
    try:
        return ImageFont.truetype('arialbd.ttf', size)
    except OSError:
        return ImageFont.load_default(size=size)


def letter(im, ch):
    d = ImageDraw.Draw(im)
    d.text((8, 4), ch, fill=(255, 255, 255), font=font(36), stroke_width=3, stroke_fill=(0, 0, 0))


def main(outdir, places_path, ta, tb):
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    places = json.loads(pathlib.Path(places_path).read_text())
    masters = {t: tifffile.imread(str(SCR / 'out' / t / 'master.tiff'), maxworkers=4) for t in (ta, tb)}
    geoms = {t: json.loads((SCR / 'tiles' / ('%s.geom.json' % t)).read_text()) for t in (ta, tb)}
    for n, name in enumerate(ORDER, 1):
        cy, cx = places[name]['centre_yx']
        gain = GAINS[name]
        meta = dict(place=name, centre_ref_yx=[cy, cx], size=SIZE, white=WHITE, gain=gain, gamma=2.2,
                    left=ta, right=tb, crops={})
        sides = []
        for t in (ta, tb):
            g = geoms[t]
            sy, sx = shift_at(g, cy, cx)
            y0 = cy - SIZE // 2 + int(round(sy))
            x0 = cx - SIZE // 2 + int(round(sx))
            c = masters[t][y0:y0 + SIZE, x0:x0 + SIZE, :3].astype(np.float32) / np.array(g['scale'], np.float32)
            v = np.clip(c * gain / WHITE, 0, 1) ** (1 / 2.2)
            im = Image.fromarray((v * 255 + 0.5).astype(np.uint8))
            letter(im, 'A' if t == ta else 'B')
            sides.append(np.asarray(im))
            meta['crops'][t] = dict(origin_yx=[y0, x0], size=SIZE, scale=g['scale'],
                                    subpixel_left=[sy - round(sy), sx - round(sx)])
        gap = np.zeros((SIZE, 4, 3), np.uint8)
        Image.fromarray(np.concatenate([sides[0], gap, sides[1]], 1)).save(outdir / ('%d-%s.png' % (n, name)))
        (outdir / ('%s.json' % name)).write_text(json.dumps(meta, indent=1) + '\n')
        print(name, meta['crops'])
    # Overview: the A render binned 8 x 8, one transform (gain 1), the places boxed and numbered.
    m = masters[ta][..., :3].astype(np.float32)
    h, w = (m.shape[0] // 8) * 8, (m.shape[1] // 8) * 8
    b = m[:h, :w].reshape(h // 8, 8, w // 8, 8, 3).mean((1, 3))
    v = np.clip(b / WHITE, 0, 1) ** (1 / 2.2)
    im = Image.fromarray((v * 255 + 0.5).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for n, name in enumerate(ORDER, 1):
        cy, cx = places[name]['centre_yx']
        y0, x0 = (cy - SIZE // 2) / 8, (cx - SIZE // 2) / 8
        d.rectangle([x0, y0, x0 + SIZE / 8, y0 + SIZE / 8], outline=(255, 210, 0), width=2)
        d.text((x0 + SIZE / 8 + 4, y0 - 2), str(n), fill=(255, 210, 0), font=font(28), stroke_width=2,
               stroke_fill=(0, 0, 0))
    im.save(outdir / 'overview.png')
    print('overview', im.size)


if __name__ == '__main__':
    main(*sys.argv[1:5])
