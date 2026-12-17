"""Lane c4-pair: native crops of the finished pictures, G1 f/8 | G2 f/7.1 | G3 f/8 repeat, at places chosen by rule.

    python -I c4crops.py places <A> <B> <C>       places from the selection and the pairs (written to an/places.json)
    python -I c4crops.py night7                   do night 7's fixed crop windows land on the same features today?
    python -I c4crops.py strips <out dir> <tagA> <tagB> <tagC> [suffix]

Pictures: dev/<tag>-full.tiff and dev/<tag>-web.tiff, the product's SDR exports with one recipe (the owner's weevil
look fitted on G1) and G1's display placement for every arm: one display transform; 16-bit codes / 257, rounded.
Places (rules fixed here before the strips were looked at):
- texture: the detail tile with the highest B2 power over its floor (G1 alone);
- glint: the glint tile with G1's brightest green sample (G1 alone);
- worst: the detail tile with the lowest g_B2(B : A | C) among tiles where the null g_B2(C : A | B) lies in 0.9..1.1
  (a stable place); best: the highest, by the same rule;
- night 7's fixed windows: step-pair's texture (origin x 7952, y 3408) and glint (x 6288, y 2192), 384 px.
Each window 384 px (native, no resampling) centred on its place; arms placed on A by the pair's local field at the
nearest selected tile (c4an pair <A> <B> <C>), rounded to whole pixels; at Web size the shift scaled by W / 9504.
A 3x enlargement (pixel repetition) of the central 128 px is written beside each native strip, as an aid only.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c4an  # noqa: E402
import numpy as np  # noqa: E402
import tifffile  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

AN = c4an.AN
DEV = c4an.SCR / 'dev'
N = 384
GAP = 4
NIGHT7 = [('n7-texture', 7952 + 192, 3408 + 192), ('n7-glint', 6288 + 192, 2192 + 192)]
STEPPAIR_CROPS = HERE.parent.parent / 'step-pair' / 'crops'


def places(A, B, C):
    sel = c4an.load_sel()
    u = c4an.used(sel)
    ys, xs = sel['ys'][u], sel['xs'][u]
    det = sel['c_detail'][u]
    pba = np.load(AN / 'pairs' / ('%s__%s.npz' % (C, B)))
    paa = np.load(AN / 'pairs' / ('%s__%s.npz' % (C, A)))
    pnc = np.load(AN / 'pairs' / ('%s__%s.npz' % (B, C)))
    pna = np.load(AN / 'pairs' / ('%s__%s.npz' % (B, A)))
    g = pba['C_B2'] / paa['C_B2']
    null = pnc['C_B2'] / pna['C_B2']
    stable = det & (null > 0.9) & (null < 1.1)
    out = []
    det_all = sel['c_detail']
    i = int(np.argmax(np.where(det_all, sel['P_B2'] / sel['floor'], -1)))
    out.append(dict(place='texture', y=int(sel['ys'][i]) + 32, x=int(sel['xs'][i]) + 32,
                    rule='detail tile with the highest B2 power over floor (G1)'))
    i = int(np.argmax(np.where(sel['c_glint'], sel['mx'], -1)))
    out.append(dict(place='glint', y=int(sel['ys'][i]) + 32, x=int(sel['xs'][i]) + 32,
                    rule='glint tile with the brightest green sample (G1)'))
    j = int(np.argmin(np.where(stable, g, np.inf)))
    out.append(dict(place='worst', y=int(ys[j]) + 32, x=int(xs[j]) + 32, g_B2=float(g[j]), null_B2=float(null[j]),
                    rule='detail tile with the lowest g_B2(%s:%s|%s), null in 0.9..1.1' % (B, A, C)))
    j = int(np.argmax(np.where(stable, g, -np.inf)))
    out.append(dict(place='best', y=int(ys[j]) + 32, x=int(xs[j]) + 32, g_B2=float(g[j]), null_B2=float(null[j]),
                    rule='detail tile with the highest g_B2(%s:%s|%s), null in 0.9..1.1' % (B, A, C)))
    for name, x, y in NIGHT7:
        out.append(dict(place=name, y=y, x=x, rule="night 7's fixed window (step-pair crops)"))
    (AN / 'places.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


def shift_for(A, tag, y, x):
    if tag == A:
        return 0.0, 0.0
    p = np.load(AN / 'pairs' / ('%s__%s.npz' % (A, tag)))
    k = int(np.argmin((p['ys'] + 32 - y) ** 2 + (p['xs'] + 32 - x) ** 2))
    return float(p['fy'][k]), float(p['fx'][k])


def label(img, text):
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    f = ImageFont.load_default()
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    d.rectangle((0, 0, r - l + 6, b - t + 6), fill=(0, 0, 0))
    d.text((3 - l, 3 - t), text, fill=(235, 235, 235), font=f)
    return np.asarray(im)


def night7():
    """Phase correlation of G1's developed crop at night 7's windows against step-pair's F1 panel (the first 384 px
    of its strip PNG, the same look on night 7's F1): the whole-pixel offset and the correlation peak."""
    rows = []
    e = tifffile.memmap(str(DEV / 'rigG1-full.tiff'))
    for name, png in (('n7-texture', 'texture-full-x7952-y3408-384px.png'), ('n7-glint', 'glint-full-x6288-y2192-384px.png')):
        ref = np.asarray(Image.open(STEPPAIR_CROPS / png).convert('L'), np.float64)[:, :N]
        x0, y0 = [int(v) for v in png.split('-x')[1].split('-384')[0].split('-y')]
        big = np.asarray(e[y0 - 128:y0 + N + 128, x0 - 128:x0 + N + 128, 1], np.float64) / 257.0
        best = None
        for dy in range(-128, 129, 2):
            for dx in range(-128, 129, 2):
                c = big[128 + dy:128 + dy + N, 128 + dx:128 + dx + N]
                a, b = ref[24:] - ref[24:].mean(), c[24:] - c[24:].mean()
                r = float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-9))
                if best is None or r > best[0]:
                    best = (r, dy, dx)
        r0 = big[128:128 + N, 128:128 + N]
        a, b = ref[24:] - ref[24:].mean(), r0[24:] - r0[24:].mean()
        same = float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-9))
        rows.append(dict(window=name, origin=[x0, y0], corr_at_same_origin=same, best_corr=best[0],
                         best_offset_dy_dx=[best[1], best[2]]))
        print(rows[-1])
    (HERE.parent / 'results' / 'night7-windows.json').write_text(json.dumps(rows, indent=1) + '\n')


def strips(dst, A, B, C, suffix=''):
    dst = pathlib.Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    tags = [A, B, C]
    lab = {A: 'G1 f/8', B: 'G2 f/7.1', C: 'G3 f/8 repeat'}
    pl = json.loads((AN / 'places.json').read_text())
    rec = dict(tags=tags, size=N, transform='product SDR export (sRGB, 16-bit) of each master with the weevil look '
               'fitted on G1 and G1\'s display placement; codes / 257, rounded', places=[])
    for size in ('full', 'web'):
        imgs = {t: tifffile.memmap(str(DEV / ('%s%s-%s.tiff' % (t, suffix, size)))) for t in tags}
        H, W = imgs[A].shape[:2]
        k = 1.0 if size == 'full' else W / 9504.0
        for p in pl:
            cy, cx = p['y'] * k, p['x'] * k
            y0 = int(np.clip(round(cy - N / 2), 0, H - N))
            x0 = int(np.clip(round(cx - N / 2), 0, W - N))
            tiles, row = [], dict(place=p['place'], size=size, origin_A=[x0, y0], arms={})
            for t in tags:
                sy, sx = shift_for(A, t, p['y'], p['x'])
                oy = int(np.clip(y0 + int(round(sy * k)), 0, H - N))
                ox = int(np.clip(x0 + int(round(sx * k)), 0, W - N))
                c = np.asarray(imgs[t][oy:oy + N, ox:ox + N, :3])
                c8 = ((c.astype(np.uint32) + 128) // 257).astype(np.uint8)
                tiles.append(np.ascontiguousarray(c8))
                row['arms'][t] = dict(origin=[ox, oy], shift_px=[round(sx * k, 3), round(sy * k, 3)])
            strip = np.zeros((N, 3 * N + 2 * GAP, 3), np.uint8)
            for i, c in enumerate(tiles):
                strip[:, i * (N + GAP):i * (N + GAP) + N] = label(c, lab[t] if False else lab[tags[i]])
            name = '%s-%s%s-x%d-y%d-%dpx.png' % (p['place'], size, suffix, x0, y0, N)
            Image.fromarray(strip).save(dst / name)
            row['file'] = name
            if size == 'full':
                z = 128
                zt = [np.repeat(np.repeat(c[(N - z) // 2:(N + z) // 2, (N - z) // 2:(N + z) // 2], 3, 0), 3, 1)
                      for c in tiles]
                zs = np.zeros((3 * z, 3 * 3 * z + 2 * GAP, 3), np.uint8)
                for i, c in enumerate(zt):
                    zs[:, i * (3 * z + GAP):i * (3 * z + GAP) + 3 * z] = label(np.ascontiguousarray(c), lab[tags[i]])
                zname = '%s-zoom3x%s-x%d-y%d-%dpx.png' % (p['place'], suffix, x0 + (N - z) // 2, y0 + (N - z) // 2, z)
                Image.fromarray(zs).save(dst / zname)
                row['zoom_file'] = zname
            rec['places'].append(row)
            print(name)
    (dst / ('crops%s.json' % suffix)).write_text(json.dumps(rec, indent=1) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'places':
        places(*sys.argv[2:5])
    elif sys.argv[1] == 'night7':
        night7()
    else:
        strips(*sys.argv[2:])
