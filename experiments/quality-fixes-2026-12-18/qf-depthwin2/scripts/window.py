"""qf-depthwin: make a depth window (qf-depthwin-window-v1) from a render's depth map.

    python -I window.py <result.depth.tif> <out dir> [key=value ...]

The depth map is the engine's `STREHL_DEPTH_MAP=on` output of an earlier render of the same capture
(`<stem>.depth.tif` and `.depth.json`: per 8 plane px cell, the focus as a fractional frame index and the
peak's contrast, 0 where filled from neighbours, capped at 50).

The steps, each a parameter (defaults in PARAMS, fixed before the first windowed render):
1. Known cells: contrast >= cmin. Every other cell is unknown and stays open (admits every frame).
2. A known cell's interval is the min and max of the known depths in its 3 x 3 neighbourhood, widened by w0
   frames each way, and by wextra more where the contrast is low (linear from cmin to cfull). A cell with fewer
   than nmin known cells in its 3 x 3 is unknown (isolated peaks: glint bokeh, specks on the ground).
3. An interval wider than wmax frames is opened (the place holds no single focus).
4. Levels 2 and coarser (mode=quant, the default): the footprint's depth distribution. Over a Gaussian of
   sigma_k = foot * 2^k / 8 cells (the band's spatial reach), the known cells' centres are histogrammed per
   frame; the interval is the weighted q and 1 - q quantiles, widened by w0 each way. Unknown cells do not vote;
   where they hold more than 1 - kmin of the footprint the coefficient stays open. At a depth step whose sides
   each hold more than q of the footprint, a coarse coefficient admits both surfaces and everything between; a
   smaller island (glint bokeh) does not widen it. mode=union takes min and max over a square of radius
   floor(2 * 2^k / 8) cells instead.
5. taper: frames over which the admission falls from 1 to 0 outside the interval (smoothstep, in the engine).

Writes window.json, window.bin and window-l0.png (level 0's interval centre and width, open cells black) plus
window-stats.txt.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

PARAMS = {'cmin': 5.0, 'cfull': 20.0, 'w0': 4.0, 'wextra': 4.0, 'nmin': 4, 'wmax': 40.0, 'foot': 1.2,
          'taper': 4.0, 'levels': 7, 'glint': 1, 'mode': 'quant', 'q': 0.1, 'kmin': 0.25, 'own': 0}
OPEN_LO, OPEN_HI = -1.0e9, 1.0e9


def main():
    tif, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    prm = dict(PARAMS)
    for kv in sys.argv[3:]:
        k, v = kv.split('=')
        prm[k] = v if isinstance(PARAMS.get(k), str) else type(PARAMS[k])(float(v))
    side = json.loads(tif.with_name(tif.name.replace('.depth.tif', '.depth.json')).read_text())
    t = tifffile.TiffFile(tif)
    d, c = t.pages[0].asarray().astype(np.float64), t.pages[1].asarray().astype(np.float64)
    ch, cw = d.shape
    assert [cw, ch] == side['cells'] and side['cell_plane_px'] == 8

    known = c >= prm['cmin']
    big, small = 1.0e9, -1.0e9
    nb = ndi.uniform_filter(known.astype(np.float64), 3, mode='constant') * 9
    lo = ndi.minimum_filter(np.where(known, d, big), 3, mode='constant', cval=big)
    hi = ndi.maximum_filter(np.where(known, d, small), 3, mode='constant', cval=small)
    conf = np.clip((c - prm['cmin']) / (prm['cfull'] - prm['cmin']), 0, 1)
    w = prm['w0'] + prm['wextra'] * (1 - conf)
    lo, hi = lo - w, hi + w
    ok = known & (nb >= prm['nmin'] - 0.5) & (hi - lo <= prm['wmax'])
    lo0, hi0 = np.where(ok, lo, OPEN_LO), np.where(ok, hi, OPEN_HI)

    levels = []
    stats = []
    if prm['mode'] == 'quant':
        nf = len(side['frames'])
        cen0 = np.where(ok, (lo0 + hi0) / 2, np.nan)
        bins = np.clip(np.round(np.nan_to_num(cen0, nan=-1)).astype(int), -1, nf)
    for k in range(int(prm['levels'])):
        r = int(2 * 2 ** k // 8) if prm['mode'] == 'union' else int(prm['foot'] * 2 ** k / 8 >= 0.5)
        if k >= 2 and prm['mode'] == 'quant':
            sig = prm['foot'] * 2 ** k / 8
            wk = ndi.gaussian_filter(ok.astype(np.float64), sig, mode='constant', truncate=3.0)
            tot = ndi.gaussian_filter(np.ones_like(wk), sig, mode='constant', truncate=3.0)
            cum = np.zeros_like(wk)
            lk = np.full(wk.shape, np.nan)
            hk = np.full(wk.shape, np.nan)
            for b in range(nf + 1):
                m = bins == b
                if not m.any():
                    continue
                cum += ndi.gaussian_filter(m.astype(np.float64), sig, mode='constant', truncate=3.0)
                frac = cum / np.maximum(wk, 1e-12)
                lk = np.where(np.isnan(lk) & (frac >= prm['q']), b, lk)
                hk = np.where(np.isnan(hk) & (frac >= 1 - prm['q']), b, hk)
            hk = np.where(np.isnan(hk), nf, hk)
            okk = (wk / tot >= prm['kmin']) & ~np.isnan(lk)
            if prm['own']:
                # Variant `own` (after Lwin's audit): a coarse coefficient is windowed only where its own cell is
                # windowed at level 0, so no place takes coarse bands from other frames than its fine bands'.
                okk &= ok
            lk, hk = lk - prm['w0'], hk + prm['w0']
            okk &= (hk - lk) <= prm['wmax'] + 2 * prm['w0']
            lk, hk = np.where(okk, lk, OPEN_LO), np.where(okk, hk, OPEN_HI)
        elif r == 0:
            lk, hk = lo0, hi0
        else:
            size = 2 * r + 1
            lk = ndi.minimum_filter(np.where(ok, lo0, big), size, mode='constant', cval=big)
            hk = ndi.maximum_filter(np.where(ok, hi0, small), size, mode='constant', cval=small)
            anyk = ndi.maximum_filter(ok.astype(np.uint8), size, mode='constant', cval=0) > 0
            wide = (hk - lk) > prm['wmax'] + 2 * prm['w0']
            okk = anyk & ~wide
            lk, hk = np.where(okk, lk, OPEN_LO), np.where(okk, hk, OPEN_HI)
        levels.append((lk.astype(np.float32), hk.astype(np.float32)))
        shut = lk > OPEN_LO / 2
        stats.append('level %d radius %s cells: windowed cells %.3f, median width %.1f frames' % (
            k, ('%.1f' % (prm['foot'] * 2 ** k / 8)) if (prm['mode'] == 'quant' and k >= 2) else r, shut.mean(), np.median((hk - lk)[shut]) if shut.any() else float('nan')))

    out.mkdir(parents=True, exist_ok=True)
    with open(out / 'window.bin', 'wb') as f:
        for lk, hk in levels:
            f.write(lk.astype('<f4').tobytes())
            f.write(hk.astype('<f4').tobytes())
    doc = {'schema': 'qf-depthwin-window-v1', 'cells': [cw, ch], 'cell_plane_px': 8,
           'analysis_origin_plane_px': side['analysis_origin_plane_px'],
           'analysis_size_plane_px': side['analysis_size_plane_px'], 'frames': side['frames'],
           'levels': len(levels), 'taper': prm['taper'], 'glint': bool(prm['glint']), 'data': 'window.bin',
           'made_from': str(tif), 'params': prm}
    (out / 'window.json').write_text(json.dumps(doc, indent=1))
    lines = ['depth map %s, %d x %d cells, %d frames' % (tif, cw, ch, len(side['frames'])),
             'params %s' % prm, 'known cells (contrast >= cmin) %.3f, kept after the neighbour and width tests %.3f'
             % (known.mean(), ok.mean())] + stats
    (out / 'window-stats.txt').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    try:
        from PIL import Image
        cen = np.where(ok, (lo0 + hi0) / 2, 0)
        wid = np.where(ok, hi0 - lo0, 0)
        n = len(side['frames'])
        img = np.zeros((ch, cw, 3), np.uint8)
        img[..., 1] = np.clip(cen / n * 255, 0, 255)
        img[..., 0] = np.clip(wid / prm['wmax'] * 255, 0, 255) * ok
        img[..., 2] = 60 * ok
        Image.fromarray(img).save(out / 'window-l0.png')
    except ImportError:
        pass


if __name__ == '__main__':
    main()
