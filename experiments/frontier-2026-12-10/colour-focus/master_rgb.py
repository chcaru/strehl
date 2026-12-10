"""Colour-focus lane: red, green and blue detail in an engine master against what the frames hold at each
colour's own focus.

  python master_rgb.py <results json (analyse_rgb.py)> <cam.tiff (render.py --cam-full)> <label> [<out json>]

The master is full-resolution, linear, camera-native RGB (no colour matrix), so its channels are the
fold's. Per subject tile and band, in the audit's contrast unit (band variance / tile mean^2):
  master_c = the master's auto power (signal + the master's own noise),
  own_c    = the frames' adjacent-plane cross-power at the colour's own focus (fit amplitude A),
  at_g_c   = the same curve read at green's focus (kept_fit x A).
T2_c = master_c / own_c. The gather, the fold's averaging and (for a restored master) the restoration
move every colour's T2; the green election moves only red's and blue's. So the lane reads
  T2_c / T2_G  against  kept_c = at_g_c / own_c
on tiles where both fits exist: if the master takes the colour at green's focus the two agree.

Tile correspondence: the same tile index (the master's lattice is the reference frame's less the
coverage scale, a few px to a few tens of px across the frame; the tile mean and a Hann window make
the band power insensitive to it; tiles in the outer two rings are left out). The master's noise is
not removed: read B1 and B2; B3 is reported but is noise-limited in red.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import measure_rgb as mr  # noqa: E402

LN4 = 4 * np.log(2)
BN = ('B1', 'B2', 'B3')


def main():
    J = json.load(open(sys.argv[1]))
    img = tifffile.imread(sys.argv[2])
    label = sys.argv[3]
    print('==', label, 'master', img.shape, img.dtype)
    if img.ndim == 3 and img.shape[0] in (3, 4) and img.shape[-1] not in (3, 4):
        img = img.transpose(1, 2, 0)
    img = img.astype(np.float32)
    H, W = img.shape[:2]
    ny, nx = 24, 37
    # the assembled picture starts 2 px inside the active area; centre the tile grid the same way
    oy = (H - 6332) // 2 if H >= 6332 else 0
    ox = (W - 9500) // 2 if W >= 9500 else 0
    P = {}
    for ci, c in enumerate('RGB'):
        plane = img[oy:, ox:, ci]
        F, M = mr.tile_ffts(plane, min(ny, plane.shape[0] // 256), min(nx, plane.shape[1] // 256))
        b, _ = mr.band_sums(np.abs(F) ** 2)
        P[c] = b / np.maximum(M, 1e-6)[..., None] ** 2
        del F
    rows = []
    for t in J['tiles']:
        j, i = t['j'], t['i']
        if not (2 <= j < ny - 2 and 2 <= i < nx - 2) or j >= P['G'].shape[0] or i >= P['G'].shape[1]:
            continue
        for b, bn in enumerate(BN):
            e = t['bands'].get(bn)
            if not e:
                continue
            row = {'j': j, 'i': i, 'band': bn}
            lv = t['level']
            row['T2_G'] = P['G'][j, i, b] / (e['G']['A'] / lv['G'] ** 2)
            for c in ('R', 'B'):
                if c in e:
                    own = e[c]['A'] / lv[c] ** 2
                    d = e[c]['z0'] - e['G']['z0']
                    row['T2_' + c] = P[c][j, i, b] / own
                    row['kept_' + c] = float(np.exp(-LN4 * d * d / e[c]['W'] ** 2))
            rows.append(row)
    out = {'label': label, 'bands': {}}
    for bn in BN:
        r = [x for x in rows if x['band'] == bn]
        s = {'tiles': len(r), 'T2_G': float(np.median([x['T2_G'] for x in r])) if r else None}
        line = ' %s: tiles %d, T2_G median %.3f' % (bn, len(r), s['T2_G'] or float('nan'))
        for c in ('R', 'B'):
            rr = [x for x in r if ('T2_' + c) in x]
            if len(rr) < 5:
                continue
            ratio = np.array([x['T2_' + c] / x['T2_G'] for x in rr])
            kept = np.array([x['kept_' + c] for x in rr])
            rng = np.random.default_rng(0)
            boot = [np.median(rng.choice(ratio, len(ratio))) for _ in range(300)]
            s[c] = {'n': len(rr), 'T2': float(np.median([x['T2_' + c] for x in rr])), 'T2_over_G': float(np.median(ratio)),
                    'T2_over_G_se': float(np.std(boot)), 'kept_fit': float(np.median(kept)),
                    'ratio_over_kept': float(np.median(ratio / kept))}
            line += ' | %s n %d: T2 %.3f, T2/T2_G %.3f (se %.3f) against kept %.3f (ratio/kept %.2f)' % (
                c, len(rr), s[c]['T2'], s[c]['T2_over_G'], s[c]['T2_over_G_se'], s[c]['kept_fit'], s[c]['ratio_over_kept'])
        out['bands'][bn] = s
        print(line)
    if len(sys.argv) > 4:
        json.dump({'summary': out, 'rows': rows}, open(sys.argv[4], 'w'))


if __name__ == '__main__':
    main()
