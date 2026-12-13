"""Lane hold-picture: native side-by-side crops for the owner, and an overview marking the places.

  python crops.py <places.json> <outdir>

For each place: a 384 px square from the furnace render (A, left) and the held render (B, right), centred on the
place's centre in H's grid. H is cut there; F is cut at that point moved by F's fitted affine shift rounded to whole
pixels (no resampling). Each crop is divided per channel by its render's exposure scale against H (tiles/<tag>.geom.json).
ONE display transform for every crop and place: linear value / WHITE, clipped to [0, 1], the sRGB curve, 8-bit. WHITE
is fixed below, from H's whole frame (the 99.9th percentile of its luma), not from any crop. A 6 px white gap between
the two crops; the letters A and B in the top-left corner of each crop, white on a black box; no other text.
Writes <place>.png, and overview.png: H's whole frame reduced 8 x 8 (box mean) under the same transform, each place's
384 px square drawn as a 2 px outline with its number (1 fine, 2 edge, 3 dark). Origins and sizes go to crops.json.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

import hp

SIZE = 384
GAP = 6


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def to8(lin, white):
    return (srgb(lin / white) * 255 + 0.5).astype(np.uint8)


def letter(im, ch, font):
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = d.textbbox((0, 0), ch, font=font)
    w, h = x1 - x0, y1 - y0
    d.rectangle([0, 0, w + 16, h + 14], fill=(0, 0, 0))
    d.text((8 - x0, 7 - y0), ch, fill=(255, 255, 255), font=font)


def main(places_path, outdir):
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    places = {k: v for k, v in json.loads(pathlib.Path(places_path).read_text()).items() if 'centre_yx' in v}
    H = hp.load('H')
    F = hp.load('F')
    gF = json.loads((hp.TIL / 'F.geom.json').read_text())
    white = float(np.percentile(H.mean(2)[::4, ::4], 99.9))
    font = ImageFont.load_default(size=34)
    meta = dict(size=SIZE, white=white, transform='linear / white, clip [0, 1], sRGB curve, 8-bit',
                F_scale=gF['scale'], places={})
    for name, p in places.items():
        cy, cx = p['centre_yx']
        y0, x0 = cy - SIZE // 2, cx - SIZE // 2
        sy, sx = hp.shift_at(gF, cy - hp.T / 2, cx - hp.T / 2)
        fy0, fx0 = y0 + int(round(sy)), x0 + int(round(sx))
        b = H[y0:y0 + SIZE, x0:x0 + SIZE]
        a = F[fy0:fy0 + SIZE, fx0:fx0 + SIZE] / np.array(gF['scale'], np.float32)
        ia, ib = Image.fromarray(to8(a, white)), Image.fromarray(to8(b, white))
        letter(ia, 'A', font)
        letter(ib, 'B', font)
        side = Image.new('RGB', (2 * SIZE + GAP, SIZE), (255, 255, 255))
        side.paste(ia, (0, 0))
        side.paste(ib, (SIZE + GAP, 0))
        side.save(outdir / ('%s.png' % name))
        meta['places'][name] = dict(A_furnace=dict(render='F', origin_yx=[fy0, fx0], size=[SIZE, SIZE],
                                                   subpixel_left_yx=[sy - round(sy), sx - round(sx)]),
                                    B_held=dict(render='H', origin_yx=[y0, x0], size=[SIZE, SIZE]))
        print(name, meta['places'][name])
    h, w = (H.shape[0] // 8) * 8, (H.shape[1] // 8) * 8
    small = H[:h, :w].reshape(h // 8, 8, w // 8, 8, 3).mean((1, 3))
    ov = Image.fromarray(to8(small, white))
    d = ImageDraw.Draw(ov)
    f2 = ImageFont.load_default(size=28)
    for n, (name, p) in enumerate(places.items(), 1):
        cy, cx = p['centre_yx']
        r = [(cx - SIZE // 2) / 8, (cy - SIZE // 2) / 8, (cx + SIZE // 2) / 8, (cy + SIZE // 2) / 8]
        d.rectangle(r, outline=(255, 200, 0), width=2)
        d.text((r[2] + 4, r[1] - 4), str(n), fill=(255, 200, 0), font=f2)
    ov.save(outdir / 'overview.png')
    meta['overview'] = dict(source='H', reduction='8 x 8 box mean', size_px=[ov.size[1], ov.size[0]],
                            numbers={str(n): k for n, k in enumerate(places, 1)})
    (outdir / 'crops.json').write_text(json.dumps(meta, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
