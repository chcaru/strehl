"""Review of lane c4-pair: strips G1 (f/8) | G2 (f/7.1) | G3 (f/8) at native scale, places chosen by rule.

    python -I crops.py

THE RULE (written before any strip was made or viewed). Tiles: the lane's detail and glint tiles. Per tile,
gn = g / L (rv.py's level-normalised gain) for f/7.1 over f/8 through G3, and the null's gn (G3 over G1 through G2).
Only tiles whose null gn B2 lies in 0.95 to 1.05.
- `low`: among detail tiles in the top quarter of G1's normalised B2 power (P_B2 / level^2), the tile whose f/7.1 gn
  B2 is nearest that group's 10th percentile (a place where f/7.1 reads low, but not an outlier);
- `typical`: the same group, nearest the median;
- `glint`: the glint tile with the lowest f/7.1 gn B2.
Each strip: 256 px native from each linear master (rigG1, rigG2, rigG3), centred on the tile, G2 and G3 placed on
G1 by the lane's field (whole pixels). Display: one transform for all three panels, gain k = 0.85 / (99.5th
percentile of G1's crop luminance), sRGB curve, 8 bits; then the same with each panel's gain divided by its
measured level ratio L against G1 (median over detail tiles, rv.py: G2 0.9516, G3 0.9983), which is what the
product's own display placement does. 3x aids: the central 96 px by pixel repetition. Origins in crops.json.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import tifffile  # noqa: E402
from PIL import Image  # noqa: E402

import c4an  # noqa: E402
import rv  # noqa: E402

OUT = HERE.parent / 'crops'
N = 256
LV = {'rigG1': 1.0, 'rigG2': 0.9516, 'rigG3': 0.9983}


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def main():
    sel, u = rv.sel_used()
    ys, xs = sel['ys'][u], sel['xs'][u]
    det, gl = sel['c_detail'][u], sel['c_glint'][u]
    p32, p31 = rv.pairfile('rigG3', 'rigG2'), rv.pairfile('rigG3', 'rigG1')
    p23, p21 = rv.pairfile('rigG2', 'rigG3'), rv.pairfile('rigG2', 'rigG1')
    m32 = rv.tile_means('rigG2', ys, xs, p32['fy'], p32['fx'])
    m31 = rv.tile_means('rigG1', ys, xs, p31['fy'], p31['fx'])
    m23 = rv.tile_means('rigG3', ys, xs, p23['fy'], p23['fx'])
    m21 = rv.tile_means('rigG1', ys, xs, p21['fy'], p21['fx'])
    gn = (p32['C_B2'] / p31['C_B2']) / (m32 / m31)
    nul = (p23['C_B2'] / p21['C_B2']) / (m23 / m21)
    q = sel['P_B2'][u] / sel['lv'][u] ** 2
    ok = (nul >= 0.95) & (nul <= 1.05)
    grp = det & ok & (q >= np.percentile(q[det], 75))
    places = {}
    idx = np.nonzero(grp)[0]
    for name, pc in (('low', 10), ('typical', 50)):
        t = np.percentile(gn[idx], pc)
        places[name] = int(idx[np.argmin(np.abs(gn[idx] - t))])
    gi = np.nonzero(gl & ok)[0]
    places['glint'] = int(gi[np.argmin(gn[gi])])
    f12, f13 = rv.pairfile('rigG1', 'rigG2'), rv.pairfile('rigG1', 'rigG3')
    ms = {t: tifffile.memmap(str(c4an.RENDER / t / 'master.tiff')) for t in ('rigG1', 'rigG2', 'rigG3')}
    rec = dict(rule=__doc__.split('THE RULE')[1].strip(), size=N, places=[])
    OUT.mkdir(parents=True, exist_ok=True)
    for name, i in places.items():
        cy, cx = int(ys[i]) + 32, int(xs[i]) + 32
        y0, x0 = cy - N // 2, cx - N // 2
        crops = {}
        org = {}
        for t, pf in (('rigG1', None), ('rigG2', f12), ('rigG3', f13)):
            dy = 0 if pf is None else int(np.rint(pf['fy'][i]))
            dx = 0 if pf is None else int(np.rint(pf['fx'][i]))
            org[t] = [x0 + dx, y0 + dy]
            crops[t] = np.nan_to_num(np.array(ms[t][y0 + dy:y0 + dy + N, x0 + dx:x0 + dx + N, :3], np.float32))
        lum = 0.2126 * crops['rigG1'][..., 0] + 0.7152 * crops['rigG1'][..., 1] + 0.0722 * crops['rigG1'][..., 2]
        k = 0.85 / float(np.percentile(lum, 99.5))
        files = {}
        for mode in ('one', 'level'):
            panels = []
            for t in ('rigG1', 'rigG2', 'rigG3'):
                kk = k if mode == 'one' else k / LV[t]
                panels.append((srgb(crops[t] * kk) * 255 + 0.5).astype(np.uint8))
                panels.append(np.full((N, 4, 3), 255, np.uint8))
            strip = np.concatenate(panels[:-1], 1)
            fn = '%s-%s-x%d-y%d-%dpx.png' % (name, mode, x0, y0, N)
            Image.fromarray(strip).save(OUT / fn)
            z = strip[N // 2 - 48:N // 2 + 48]
            z = np.concatenate([z[:, j * (N + 4) + N // 2 - 48:j * (N + 4) + N // 2 + 48] for j in range(3)] if True
                               else [], 1)
            z = np.repeat(np.repeat(z, 3, 0), 3, 1)
            sep = np.full((z.shape[0], 12, 3), 255, np.uint8)
            z = np.concatenate([z[:, :288], sep, z[:, 288:576], sep, z[:, 576:]], 1)
            fz = '%s-%s-zoom3x-x%d-y%d-96px.png' % (name, mode, x0 + N // 2 - 48, y0 + N // 2 - 48)
            Image.fromarray(z).save(OUT / fz)
            files[mode] = [fn, fz]
        rec['places'].append(dict(place=name, tile=[int(xs[i]), int(ys[i])], gn_B2=float(gn[i]), null_gn_B2=float(nul[i]),
                                  gain=k, origins_xy=org, files=files))
        print(name, 'tile x %d y %d gn %.3f null %.3f' % (xs[i], ys[i], gn[i], nul[i]), files)
    (OUT / 'crops.json').write_text(json.dumps(rec, indent=1) + '\n')


if __name__ == '__main__':
    main()
