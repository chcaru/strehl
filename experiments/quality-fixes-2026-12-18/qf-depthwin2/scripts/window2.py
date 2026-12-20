"""qf-depthwin2: make a stage-one depth window (qf-depthwin-window-v2) from a plain render's outputs.

    python -I window2.py <result.depth.tif> <out dir> [key=value ...]

Inputs from the plain render of the same capture (the build with the switch off, `STREHL_DEPTH_MAP=on`):
`<stem>.depth.tif/.json` (per 8 plane px cell, the focus and its contrast) and, with `peaks=<dir>`, the file
`STREHL_QF_DEPTH_PEAKS` wrote (`peaks.json`, `peaks.bin`: per cell the first and the second through-focus peak of
the finest band, depth and contrast; 0 contrast where none).

Window v1's steps (window.py, unchanged constants) give interval 1 per cell and level. Stage one adds:
- Interval 2 at levels 0 and 1 (fine levels): where the cell's second peak has contrast >= cmin2 and is
  supported (at least `sup2` of its 8 neighbours hold a first or second peak within w0 of it), [d2 - w, d2 + w]
  with the same width rule as interval 1; else empty. A cell unknown for interval 1 but with a supported second
  peak stays open (unknown means open).
- At levels 2 and coarser both peaks vote in the footprint's depth distribution (each supported second peak is one
  more vote), so interval 2 is empty there.
- `mean` (0 or 1) and `mean_widen` (frames): the windowed ensemble mean, read by the engine.
- The fused-highlight rule (`fused` > 0, with `master=<the plain render's master.tiff>`): cells holding a pixel
  whose luma is over `fused` times white (a fused glint), grown by `fused_grow` cells, are open at the levels
  below `fused_levels` (both intervals open there).

Writes window.json (schema v2) and window.bin: for each level, lo1, hi1, lo2, hi2 (cw * ch f32 each). Open is
lo1 = -1e9, hi1 = 1e9; an empty interval 2 is lo2 = 1e9, hi2 = -1e9.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

PARAMS = {'cmin': 5.0, 'cfull': 20.0, 'w0': 4.0, 'wextra': 4.0, 'nmin': 4, 'wmax': 40.0, 'foot': 1.2,
          'taper': 4.0, 'levels': 7, 'glint': 1, 'q': 0.1, 'kmin': 0.25, 'peaks': '', 'cmin2': 5.0, 'sup2': 2,
          'two': 1, 'mean': 1, 'mean_widen': 0.0, 'master': '', 'fused': 0.0, 'fused_levels': 2,
          'fused_grow': 1}
OPEN_LO, OPEN_HI = -1.0e9, 1.0e9
EMPTY_LO, EMPTY_HI = 1.0e9, -1.0e9


def main():
    tif, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    prm = dict(PARAMS)
    for kv in sys.argv[3:]:
        k, v = kv.split('=', 1)
        prm[k] = v if isinstance(PARAMS.get(k), str) else type(PARAMS[k])(float(v))
    side = json.loads(tif.with_name(tif.name.replace('.depth.tif', '.depth.json')).read_text())
    t = tifffile.TiffFile(tif)
    d, c = t.pages[0].asarray().astype(np.float64), t.pages[1].asarray().astype(np.float64)
    ch, cw = d.shape
    nf = len(side['frames'])
    assert [cw, ch] == side['cells'] and side['cell_plane_px'] == 8

    # Interval 1: window v1, unchanged.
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

    # Interval 2: the supported second peak.
    ok2 = np.zeros_like(ok)
    d2 = np.zeros_like(d)
    stats2 = 'no peaks file: one depth per cell'
    if prm['peaks'] and prm['two']:
        pdir = pathlib.Path(prm['peaks'])
        pj = json.loads((pdir / 'peaks.json').read_text())
        assert pj['cells'] == [cw, ch] and pj['frames'] == nf, (pj['cells'], pj['frames'], cw, ch, nf)
        pk = np.fromfile(pdir / 'peaks.bin', '<f4').reshape(4, ch, cw).astype(np.float64)
        p1, c1, p2, c2 = pk
        has2 = c2 >= prm['cmin2']
        # Support: neighbours holding a first or second peak within w0 of this second peak.
        sup = np.zeros_like(d)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                q1 = np.roll(np.roll(p1, dy, 0), dx, 1)
                k1 = np.roll(np.roll(c1 >= prm['cmin'], dy, 0), dx, 1)
                q2 = np.roll(np.roll(p2, dy, 0), dx, 1)
                k2 = np.roll(np.roll(c2 >= prm['cmin2'], dy, 0), dx, 1)
                sup += ((k1 & (np.abs(q1 - p2) <= prm['w0'])) | (k2 & (np.abs(q2 - p2) <= prm['w0']))).astype(float)
        ok2 = has2 & (sup >= prm['sup2'])
        d2 = p2
        stats2 = ('second peaks: cells with one %.4f, supported %.4f; at cells windowed by interval 1 %.4f'
                  % (has2.mean(), ok2.mean(), (ok2 & ok).mean()))
    conf2 = np.clip((c - prm['cmin']) / (prm['cfull'] - prm['cmin']), 0, 1)
    w2 = prm['w0'] + prm['wextra'] * (1 - conf2)
    lo20 = np.where(ok & ok2, d2 - w2, EMPTY_LO)
    hi20 = np.where(ok & ok2, d2 + w2, EMPTY_HI)

    # Coarse levels: the footprint's distribution of every vote (first depths of windowed cells, supported
    # second depths of windowed cells).
    cen0 = np.where(ok, (lo0 + hi0) / 2, np.nan)
    bins1 = np.clip(np.round(np.nan_to_num(cen0, nan=-1)).astype(int), -1, nf)
    bins2 = np.where(ok & ok2, np.clip(np.round(d2).astype(int), 0, nf), -1)
    fusedcell = np.zeros_like(ok)
    if prm['fused'] > 0:
        m = tifffile.memmap(prm['master'], mode='r')
        H, W = m.shape[:2]
        cmax = np.zeros((ch, cw))
        L = np.array([0.2126, 0.7152, 0.0722], np.float32)
        for r in range(0, ch):
            a = np.asarray(m[r * 16:(r + 1) * 16, :cw * 16]).astype(np.float32) @ L
            cmax[r] = a.reshape(a.shape[0], cw, 16).max(axis=(0, 2))
        fusedcell = cmax > prm['fused']
        if prm['fused_grow'] > 0:
            fusedcell = ndi.binary_dilation(fusedcell, iterations=int(prm['fused_grow']))
    levels, stats = [], []
    for k in range(int(prm['levels'])):
        if k >= 2:
            sig = prm['foot'] * 2 ** k / 8
            g = lambda a: ndi.gaussian_filter(a.astype(np.float64), sig, mode='constant', truncate=3.0)  # noqa: E731
            wk = g(ok)
            tot = g(np.ones_like(ok))
            wv = wk + g(bins2 >= 0)
            cum = np.zeros_like(wk)
            lk = np.full(wk.shape, np.nan)
            hk = np.full(wk.shape, np.nan)
            for b in range(nf + 1):
                m = (bins1 == b).astype(np.float64) + (bins2 == b)
                if not m.any():
                    continue
                cum += g(m)
                frac = cum / np.maximum(wv, 1e-12)
                lk = np.where(np.isnan(lk) & (frac >= prm['q']), b, lk)
                hk = np.where(np.isnan(hk) & (frac >= 1 - prm['q']), b, hk)
            hk = np.where(np.isnan(hk), nf, hk)
            okk = (wk / tot >= prm['kmin']) & ~np.isnan(lk)
            lk, hk = lk - prm['w0'], hk + prm['w0']
            okk &= (hk - lk) <= prm['wmax'] + 2 * prm['w0']
            lk, hk = np.where(okk, lk, OPEN_LO), np.where(okk, hk, OPEN_HI)
            l2, h2 = np.full_like(lk, EMPTY_LO), np.full_like(hk, EMPTY_HI)
        else:
            lk, hk, l2, h2 = lo0, hi0, lo20, hi20
        if k < prm['fused_levels'] and fusedcell.any():
            lk, hk = np.where(fusedcell, OPEN_LO, lk), np.where(fusedcell, OPEN_HI, hk)
            l2, h2 = np.where(fusedcell, EMPTY_LO, l2), np.where(fusedcell, EMPTY_HI, h2)
        levels.append([a.astype(np.float32) for a in (lk, hk, l2, h2)])
        shut = lk > OPEN_LO / 2
        stats.append('level %d: windowed cells %.3f, median width %.1f frames, with a second interval %.4f' % (
            k, shut.mean(), np.median((hk - lk)[shut]) if shut.any() else float('nan'), (l2 < EMPTY_LO / 2).mean()))

    out.mkdir(parents=True, exist_ok=True)
    with open(out / 'window.bin', 'wb') as f:
        for arrs in levels:
            for a in arrs:
                f.write(a.astype('<f4').tobytes())
    doc = {'schema': 'qf-depthwin-window-v2', 'cells': [cw, ch], 'cell_plane_px': 8,
           'analysis_origin_plane_px': side['analysis_origin_plane_px'],
           'analysis_size_plane_px': side['analysis_size_plane_px'], 'frames': side['frames'],
           'levels': len(levels), 'taper': prm['taper'], 'glint': bool(prm['glint']), 'mean': bool(prm['mean']),
           'mean_widen': prm['mean_widen'], 'data': 'window.bin', 'made_from': str(tif), 'params': prm}
    (out / 'window.json').write_text(json.dumps(doc, indent=1))
    lines = ['depth map %s, %d x %d cells, %d frames' % (tif, cw, ch, nf), 'params %s' % prm,
             'known cells %.3f, windowed at level 0 %.3f; fused cells opened %.4f' % (known.mean(), ok.mean(),
                                                                                     fusedcell.mean()), stats2] + stats
    (out / 'window-stats.txt').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
