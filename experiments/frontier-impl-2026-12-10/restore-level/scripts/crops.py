"""Lane restore-level: native crops, one display transform for every panel.

    python -I crops.py <gain json> <out dir> <panel tag> [<panel tag> ...] --ref <tag>

Places, chosen by rule from <gain json> (gain.py's per-tile gains of the F2 window) before any crop is looked at:
- 'largest': the detail tile where B2 gain differs most between the first two panel tags;
- 'second': the next such tile at least 1 000 px from the first;
- 'ground': the 384 px box (on a 64 px grid, 400 px inside the frame) with the lowest mean green in the first
  panel: the black ground, where the noise gate should leave every pixel alone.
Each crop is 384 x 384 master px, centred on the place, no resampling. A panel from another capture (tag not starting
with the first panel's arm) is placed on the first by whole-pixel phase correlation over a 768 px box (green).
Display: linear master green-balanced as written (RGB), times 1 (1.0, the sensor-normalised reference white, is
white), the sRGB curve, 8 bits; the same for every panel. Labels are burnt in above each panel.
Writes <place>-x<X>-y<Y>-384px.png strips and crops.json (origins, shifts, per-crop gains).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

RENDER = pathlib.Path('C:/strehl-scratch/impl/restore-level/render')
C = 384


def srgb(v):
    v = np.clip(v, 0.0, 1.0)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def load(tag):
    return tifffile.memmap(str(RENDER / tag / 'master.tiff'))


def shift_of(a, b):
    """Integer (dy, dx) to add to b's origin so b's content lands on a's."""
    fa = np.fft.fft2(a - a.mean())
    fb = np.fft.fft2(b - b.mean())
    r = fa * np.conj(fb)
    r /= np.abs(r) + 1e-12
    c = np.abs(np.fft.ifft2(r))
    dy, dx = np.unravel_index(np.argmax(c), c.shape)
    h, w = a.shape
    dy = dy - h if dy > h // 2 else dy
    dx = dx - w if dx > w // 2 else dx
    return -int(dy), -int(dx)


def main(gain_json, out_dir, *rest):
    tags = [t for t in rest]
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads(pathlib.Path(gain_json).read_text())
    pt = data['per_tile']
    ys, xs = np.array(pt['ys']), np.array(pt['xs'])
    ga = np.array(pt['%s_B2' % tags[0]])
    gb = np.array(pt['%s_B2' % tags[1]])
    diff = np.abs(ga - gb)
    order = np.argsort(-diff)
    first = order[0]
    second = next(i for i in order[1:] if np.hypot(ys[i] - ys[first], xs[i] - xs[first]) > 1000)
    places = {'largest': (int(ys[first]) + 32, int(xs[first]) + 32),
              'second': (int(ys[second]) + 32, int(xs[second]) + 32)}
    m0 = load(tags[0])
    h, w = m0.shape[:2]
    g0 = np.asarray(m0[..., 1])
    best = None
    for y in range(400, h - 400 - C, 64):
        for x in range(400, w - 400 - C, 64):
            v = float(g0[y:y + C:8, x:x + C:8].mean())
            if best is None or v < best[0]:
                best = (v, y + C // 2, x + C // 2)
    places['ground'] = (best[1], best[2])
    arm0 = tags[0].split('-')[0]
    record = {'display': 'linear RGB master x1, sRGB curve, 8 bits; 1.0 = white', 'panels': tags, 'places': {}}
    for name, (cy, cx) in places.items():
        y0, x0 = cy - C // 2, cx - C // 2
        panels, shifts = [], {}
        for tag in tags:
            m = load(tag)
            dy = dx = 0
            if tag.split('-')[0] != arm0 and name == 'ground':
                dy, dx = record['places']['largest']['shifts_dy_dx'][tag]
            elif tag.split('-')[0] != arm0:
                B = 768
                by, bx = max(0, cy - B // 2), max(0, cx - B // 2)
                a = np.asarray(m0[by:by + B, bx:bx + B, 1], dtype=np.float64)
                b = np.asarray(m[by:by + B, bx:bx + B, 1], dtype=np.float64)
                dy, dx = shift_of(a, b)
            shifts[tag] = [dy, dx]
            crop = np.asarray(m[y0 + dy:y0 + dy + C, x0 + dx:x0 + dx + C, :], dtype=np.float64)
            panels.append((tag, (srgb(np.nan_to_num(crop)) * 255 + 0.5).astype(np.uint8)))
        pad, lab = 8, 18
        strip = Image.new('RGB', (len(panels) * (C + pad) - pad, C + lab), (40, 40, 40))
        draw = ImageDraw.Draw(strip)
        for i, (tag, arr) in enumerate(panels):
            strip.paste(Image.fromarray(arr, 'RGB'), (i * (C + pad), lab))
            draw.text((i * (C + pad) + 4, 3), tag, fill=(230, 230, 230))
        fn = '%s-x%d-y%d-384px.png' % (name, x0, y0)
        strip.save(out / fn)
        cell = {'file': fn, 'origin_xy': [x0, y0], 'size': C, 'shifts_dy_dx': shifts}
        if name != 'ground':
            i = first if name == 'largest' else second
            cell['tile_B2_gain'] = {tags[0]: float(ga[i]), tags[1]: float(gb[i])}
        record['places'][name] = cell
        print(name, json.dumps(cell))
    (out / 'crops.json').write_text(json.dumps(record, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
