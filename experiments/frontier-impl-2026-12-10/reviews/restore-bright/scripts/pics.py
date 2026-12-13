"""Reviewer of restore-bright: (1) the lane's picture re-rendered from the reviewer's masters and compared pixel by pixel;
(2) one side-by-side native crop per measured thin structure.

  python -I pics.py <lane pictures dir> <out dir> <windows.json>

(1) For each lane picture (1-detail, 2-dark, 3-glints): the crop at the origins its JSON records, from this review's
B6 and B7-rb masters, through the lane's transform (sbs.py: value / per-channel scale * gain / 0.12, clipped, gamma
1/2.2, 8-bit, + 0.5 rounding); compared with the PNG outside the letter boxes (top-left 64 x 48 of each side).
(2) For each window in windows.json: a SIZE px crop centred on the window, in each render (A = B6, B = B7-rb), cut at
the render's geometry shift rounded to whole pixels, divided per channel by its exposure scale, the lane's transform
at gain 1; A left, B right, 4 px black gap, the letter in the top-left corner. Origins in <name>.json.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, 'C:/strehl-scratch/impl/review-restore/scripts')
from thin import geom, shift_at  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/review-restore')
SIZE = 192


def font(size):
    try:
        return ImageFont.truetype('arialbd.ttf', size)
    except OSError:
        return ImageFont.load_default(size=size)


def show(c, scale, gain):
    v = np.clip(c.astype(np.float32) / np.array(scale, np.float32) * gain / 0.12, 0, 1) ** (1 / 2.2)
    return (v * 255 + 0.5).astype(np.uint8)


def main(lane_dir, out_dir, windows):
    lane_dir, out_dir = pathlib.Path(lane_dir), pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    masters = {t: tifffile.imread(str(SCR / 'out' / t / 'master.tiff'), maxworkers=4) for t in ('B6', 'B7-rb')}
    for n, name in enumerate(['detail', 'dark', 'glints'], 1):
        meta = json.loads((lane_dir / ('%s.json' % name)).read_text())
        png = np.asarray(Image.open(lane_dir / ('%d-%s.png' % (n, name))).convert('RGB'))
        sides = []
        for t in (meta['left'], meta['right']):
            y0, x0 = meta['crops'][t]['origin_yx']
            s = meta['size']
            sides.append(show(masters[t][y0:y0 + s, x0:x0 + s, :3], meta['crops'][t]['scale'], meta['gain']))
        s = meta['size']
        mine = np.concatenate([sides[0], np.zeros((s, 4, 3), np.uint8), sides[1]], 1)
        mask = np.ones(mine.shape[:2], bool)
        mask[:48, :64] = False
        mask[:48, s + 4:s + 4 + 64] = False
        diff = np.abs(mine.astype(int) - png.astype(int))[mask]
        print('%s: shape %s vs %s; pixels outside the letters differing: %d of %d; max |diff| %d' % (
            name, mine.shape, png.shape, int((diff > 0).any(-1).sum()), int(mask.sum()), int(diff.max())))
    spec = json.loads(pathlib.Path(windows).read_text())
    for name, (y0, y1, x0, x1) in spec.items():
        cy, cx = (y0 + y1) // 2, (x0 + x1) // 2
        meta = dict(structure=name, centre_ref_yx=[cy, cx], size=SIZE, white=0.12, gain=1.0, gamma=2.2,
                    left='B6', right='B7-rb', crops={})
        sides = []
        for t in ('B6', 'B7-rb'):
            g = geom(t)
            sy, sx = shift_at(g, cy, cx)
            oy, ox = cy - SIZE // 2 + int(round(sy)), cx - SIZE // 2 + int(round(sx))
            im = Image.fromarray(show(masters[t][oy:oy + SIZE, ox:ox + SIZE, :3], g['scale'], 1.0))
            d = ImageDraw.Draw(im)
            d.text((6, 2), 'A' if t == 'B6' else 'B', fill=(255, 255, 255), font=font(28), stroke_width=3,
                   stroke_fill=(0, 0, 0))
            sides.append(np.asarray(im))
            meta['crops'][t] = dict(origin_yx=[oy, ox], size=SIZE, scale=g['scale'],
                                    subpixel_left=[sy - round(sy), sx - round(sx)])
        Image.fromarray(np.concatenate([sides[0], np.zeros((SIZE, 4, 3), np.uint8), sides[1]], 1)).save(
            out_dir / ('thin-%s.png' % name))
        (out_dir / ('thin-%s.json' % name)).write_text(json.dumps(meta, indent=1) + '\n')
        print(name, meta['crops'])


if __name__ == '__main__':
    main(*sys.argv[1:4])
