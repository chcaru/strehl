"""Lane step-pair: native and Web-size strips of the developed pictures at places chosen by rule.

    python -I crops.py places <worst pair R__X> [<worst glint pair R__X>]
    python -I crops.py strips <out dir> <tag> [<tag> ...]

Pictures: C:/strehl-scratch/impl/step-pair/dev/<tag>-full.tiff and <tag>-web.tiff, the product's SDR exports
(sRGB, 16-bit) of each master with one recipe (the owner's weevil look, fitted once on F1; step-pair-develop.rs).
One display transform for every arm: that export, 16-bit codes to 8-bit by rounding (code / 257).

places (written to an/places.json):
- texture: the kept detail tile (an.py select) with the highest B2 power over its floor, i.e. the most detailed
  in-focus place in the band (chosen on F1 alone, before any pair);
- glint: the kept glint tile with F1's brightest green sample (F1 alone);
- worst: the detail tile with the lowest T2 in the named pair (the metric's single worst place);
- worst-glint: the glint tile with the lowest T2 in the named pair, if a second pair name is given.
Each window is 384 px centred on its tile, clipped to the frame. Arms are placed on F1 by the pair's affine field
(an.py pair <F1> <tag>), rounded to whole pixels at the window's centre (no resampling); at Web size the same
shift scaled by 2546 / 9504 and rounded. Origins, shifts and sizes go to <out dir>/crops.json.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

import os  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/step-pair')
AN = pathlib.Path(os.environ.get('STEP_PAIR_AN', str(SCR / 'an')))
DEV = pathlib.Path(os.environ.get('STEP_PAIR_DEV', str(SCR / 'dev')))
N = 384
GAP = 4
LABEL = {'F1': 'F1 step 8', 'C1': 'C1 step 12', 'F2': 'F2 step 8 repeat', 'F1k3': 'F1 thinned to step 24',
         'F1k2': 'F1 thinned to step 16', 'F1k4': 'F1 thinned to step 32', 'P': 'P product step 12',
         'C1g2': 'C1 groups every 2nd'}


def places(worst_pair, worst_glint_pair=None):
    z = np.load(AN / 'select.npz')
    det = z['kept'] & ~z['glint']
    ys, xs = z['ys'], z['xs']
    out = []
    i = int(np.argmax(np.where(det, z['P2'] / z['floor'], -1)))
    out.append(dict(place='texture', y=int(ys[i]) + 32, x=int(xs[i]) + 32, rule='kept detail tile, highest B2 power '
                    'over floor (F1)', focus=float(z['foc'][i])))
    i = int(np.argmax(np.where(z['glint'], z['mx'], -1)))
    out.append(dict(place='glint', y=int(ys[i]) + 32, x=int(xs[i]) + 32, rule='kept glint tile, brightest green '
                    'sample (F1)', focus=float(z['foc'][i])))
    for name, pr, cl in (('worst', worst_pair, 'detail'), ('worst-glint', worst_glint_pair, 'glint')):
        if pr is None:
            continue
        p = np.load(AN / 'pairs' / (pr + '.npz'))
        use = z['kept'] | z['flat'] | z['beyond']
        m = (det if cl == 'detail' else z['glint'])[use]
        t2 = np.where(m, p['TB2'], np.inf)
        j = int(np.argmin(t2))
        out.append(dict(place=name, y=int(p['ys'][j]) + 32, x=int(p['xs'][j]) + 32, rule='%s tile with the lowest '
                        'T2 in %s' % (cl, pr), T2=float(t2[j]), focus=float(z['foc'][use][j])))
    (AN / 'places.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


def shift_for(tag, y, x):
    if tag == 'F1':
        return 0.0, 0.0
    # pair files are named by render: the rig lane's masters as rig<arm>, this lane's thinned arms as <arm>
    p = AN / 'pairs' / ('F1__%s.json' % tag)
    for cand in ('rigF1__rig%s.json' % tag, 'rigF1__%s.json' % tag):
        if not p.exists():
            p = AN / 'pairs' / cand
    g = json.loads(p.read_text())['geom']
    return (g['cy'][0] + g['cy'][1] * y + g['cy'][2] * x, g['cx'][0] + g['cx'][1] * y + g['cx'][2] * x)


def label(img, text):
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    f = ImageFont.load_default()
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    d.rectangle((0, 0, r - l + 6, b - t + 6), fill=(0, 0, 0))
    d.text((3 - l, 3 - t), text, fill=(235, 235, 235), font=f)
    return np.asarray(im)


def strips(dst, tags):
    dst = pathlib.Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    pl = json.loads((AN / 'places.json').read_text())
    rec = dict(tags=tags, size=N, transform='product SDR export (sRGB) of each master with the weevil look fitted on '
               'F1; 16-bit codes / 257, rounded', places=[])
    for size in ('full', 'web'):
        imgs = {t: tifffile.memmap(str(DEV / ('%s-%s.tiff' % (t, size)))) for t in tags}
        H, W = imgs[tags[0]].shape[:2]
        k = 1.0 if size == 'full' else W / 9504.0
        for p in pl:
            cy, cx = p['y'] * k, p['x'] * k
            y0 = int(np.clip(round(cy - N / 2), 0, H - N))
            x0 = int(np.clip(round(cx - N / 2), 0, W - N))
            tiles, row = [], dict(place=p['place'], size=size, origin_F1=[x0, y0], arms={})
            for t in tags:
                sy, sx = shift_for(t, p['y'], p['x'])
                iy, ix = int(round(sy * k)), int(round(sx * k))
                oy = int(np.clip(y0 + iy, 0, H - N))
                ox = int(np.clip(x0 + ix, 0, W - N))
                c = np.asarray(imgs[t][oy:oy + N, ox:ox + N, :3])
                c8 = ((c.astype(np.uint32) + 128) // 257).astype(np.uint8) if c.dtype == np.uint16 else c
                tiles.append(label(np.ascontiguousarray(c8), LABEL.get(t, t)))
                row['arms'][t] = dict(origin=[ox, oy], shift_px=[round(sx * k, 3), round(sy * k, 3)])
            strip = np.zeros((N, len(tiles) * N + GAP * (len(tiles) - 1), 3), np.uint8)
            for i, c in enumerate(tiles):
                strip[:, i * (N + GAP):i * (N + GAP) + N] = c
            name = '%s-%s-x%d-y%d-%dpx.png' % (p['place'], size, x0, y0, N)
            Image.fromarray(strip).save(dst / name)
            row['file'] = name
            rec['places'].append(row)
            print(name)
    (dst / 'crops.json').write_text(json.dumps(rec, indent=1) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'places':
        places(*sys.argv[2:])
    else:
        strips(sys.argv[2], sys.argv[3:])
