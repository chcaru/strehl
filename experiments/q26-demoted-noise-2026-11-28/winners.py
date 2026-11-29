"""Q26 noise follow-up: which frames win plain ground, from a STREHL_PYRAMID_WEIGHT_DUMP.

  python winners.py PREFIX MASTER.tiff DEMOTED_CSV [--out OUT.json]

PREFIX is the dump's path prefix (`<prefix>-dims.json`, `-b<k>-arg.i32`, `-b<k>-blend.f32`,
`-b<k>-ztile.f32`, written by the fold of the render whose linear master is MASTER). The dump
must carry `labels` (the frames' stack indices; null means the fold did not label every frame
and the script refuses). DEMOTED_CSV: the demoted planes' indices, as the render's log names them.

Ground: the darkest fifth of 256 px tiles of MASTER's green (the harness's and ground-noise.py's
choice); subject: the brightest fifth. Output tiles map onto each band's grid proportionally
(the analysis rect is the output's, resampled).

Per band k (0..3) and class: the share of coefficients the ensemble gate leaves selecting
(blend > 0.5) where a frame cleared the per-frame gate (arg >= 0), and among those the share
whose winner (the frame of largest weight) is a demoted plane, the winner's median share of the
coefficient's weight (`conc`; 1/frames is a plain mean) and the median participation ratio, against its share of the frames (the null for winners spread
over frames alike); per ground tile, the same share, summarised by its quartiles and by the
fraction of ground tiles where demoted planes win more than half. From `ztile`: each frame's
median energy in its own noise units over the ztiles inside ground (at least 90 % of a ztile's
coefficients ground), demoted against the others.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import tifffile

T = 256


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('prefix')
    ap.add_argument('master')
    ap.add_argument('demoted')
    ap.add_argument('--out')
    a = ap.parse_args()
    dims = json.loads(Path(a.prefix + '-dims.json').read_text())
    labels = dims['labels']
    assert labels is not None and len(labels) == dims['frames'], 'the dump does not label its frames'
    labels = np.array(labels)
    frames = len(labels)
    demoted = sorted(int(v) for v in a.demoted.split(','))
    is_demoted_pos = np.isin(labels, demoted)
    assert is_demoted_pos.sum() == len(demoted), ('demoted planes missing from the fold', demoted)
    g = tifffile.imread(a.master)[..., 1].astype(np.float32)
    H, W = g.shape
    tiles = [(y, x) for y in range(0, H - T + 1, T) for x in range(0, W - T + 1, T)]
    mean = np.array([g[y:y + T, x:x + T].mean() for y, x in tiles])
    classes = {'ground': mean <= np.percentile(mean, 20), 'subject': mean >= np.percentile(mean, 80)}
    del g
    out = {'prefix': a.prefix, 'master': a.master, 'frames': frames, 'demoted': demoted,
           'demoted_share_of_frames': len(demoted) / frames, 'tiles': len(tiles),
           'class_tiles': {k: int(v.sum()) for k, v in classes.items()}, 'bands': []}
    for b in dims['bands']:
        k, w, h = b['k'], b['w'], b['h']
        if k > 3 or not b.get('blend'):
            continue
        arg = np.fromfile(f'{a.prefix}-b{k}-arg.i32', dtype='<i4').reshape(h, w)
        blend = np.fromfile(f'{a.prefix}-b{k}-blend.f32', dtype='<f4').reshape(h, w)
        conc = np.fromfile(f'{a.prefix}-b{k}-conc.f32', dtype='<f4').reshape(h, w)
        neff = np.fromfile(f'{a.prefix}-b{k}-neff.f32', dtype='<f4').reshape(h, w)
        win_demoted = np.zeros((h, w), bool)
        ok = arg >= 0
        win_demoted[ok] = is_demoted_pos[arg[ok]]
        sel = ok & (blend > 0.5)
        sy, sx = h / H, w / W
        rec = {'k': k, 'w': w, 'h': h}
        masks = {}
        for name, cls in classes.items():
            m = np.zeros((h, w), bool)
            per_tile = []
            for (y, x), c in zip(tiles, cls):
                if not c:
                    continue
                y0, y1 = int(round(y * sy)), int(round((y + T) * sy))
                x0, x1 = int(round(x * sx)), int(round((x + T) * sx))
                m[y0:y1, x0:x1] = True
                s = sel[y0:y1, x0:x1]
                if s.sum() > 0:
                    per_tile.append(float(win_demoted[y0:y1, x0:x1][s].mean()))
            masks[name] = m
            n = int(sel[m].sum())
            rec[name] = {
                'coefficients': int(m.sum()),
                'selected_share': float(sel[m].mean()),
                'mean_blend': float(blend[m].mean()),
                'demoted_share_of_selected_winners': float(win_demoted[m & sel].mean()) if n else None,
                'median_winner_weight_share_selected': float(np.nanmedian(conc[m & sel])) if n else None,
                'median_neff_selected': float(np.nanmedian(neff[m & sel])) if n else None,
                'median_winner_weight_share_selected_demoted_winners': float(np.nanmedian(conc[m & sel & win_demoted]))
                if (m & sel & win_demoted).any() else None,
                'per_tile_demoted_share_q25_q50_q75': [float(v) for v in np.percentile(per_tile, [25, 50, 75])]
                if per_tile else None,
                'tiles_where_demoted_win_over_half': float(np.mean(np.array(per_tile) > 0.5)) if per_tile else None,
            }
        zt = b.get('ztile')
        if zt:
            t, (tx, ty) = zt['tile'], zt['tiles']
            z = np.fromfile(f'{a.prefix}-b{k}-ztile.f32', dtype='<f4').reshape(frames, ty, tx)
            gm = masks['ground']
            inside = np.zeros((ty, tx), bool)
            for j in range(ty):
                for i in range(tx):
                    blk = gm[j * t:(j + 1) * t, i * t:(i + 1) * t]
                    inside[j, i] = blk.size > 0 and blk.mean() >= 0.9
            per_frame = np.median(z[:, inside], axis=1) if inside.any() else np.full(frames, np.nan)
            zd, za = per_frame[is_demoted_pos], per_frame[~is_demoted_pos]
            rec['ztile_ground'] = {
                'ztiles': int(inside.sum()),
                'demoted_median_z': float(np.median(zd)), 'others_median_z': float(np.median(za)),
                'ratio': float(np.median(zd) / np.median(za)),
                'demoted_min_max': [float(zd.min()), float(zd.max())],
                'others_p5_p95': [float(v) for v in np.percentile(za, [5, 95])],
                'per_frame': {int(labels[p]): float(per_frame[p]) for p in range(frames)},
            }
        out['bands'].append(rec)
        gr = rec['ground']
        line = (f"band {k}: ground selected {100 * gr['selected_share']:.1f} %, demoted win "
                f"{gr['demoted_share_of_selected_winners']:.3f} of them (null {out['demoted_share_of_frames']:.3f}), "
                f"winner's weight share {gr['median_winner_weight_share_selected']:.3f}, n_eff {gr['median_neff_selected']:.1f}; "
                f"subject {rec['subject']['demoted_share_of_selected_winners']}")
        if 'ztile_ground' in rec:
            zg = rec['ztile_ground']
            line += f"; ground z demoted {zg['demoted_median_z']:.3f} others {zg['others_median_z']:.3f} ratio {zg['ratio']:.3f}"
        print(line)
    text = json.dumps(out, indent=1)
    if a.out:
        Path(a.out).write_text(text + '\n')


if __name__ == '__main__':
    main()
