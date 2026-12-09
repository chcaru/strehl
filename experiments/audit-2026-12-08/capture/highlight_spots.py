"""Highlight spots: where the base exposure clips, what the shorter tiers carry.

  python highlight_spots.py <measure folder> <out json>

A tile is a highlight spot at plane k when the base group there has a clipped sample and a shorter
group at the same plane has none. The plane is chosen per tile on the short group's B1 signal (a
selector: B1 is biased up by it; B2/B3 are read at the plane chosen on B1). Reported per tier: tiles,
the signal and noise of one short group per band and its SNR, beside the base group's SNR on unclipped
in-focus tiles of the same stack for scale. The read-noise correlation bias (noise_bias.py) is a few
percent of the noise at the 1/100 s tier's levels, so SNR below about 0.1 is not distinguishable from 0.
"""
import json
import pathlib
import sys

import numpy as np

folder = pathlib.Path(sys.argv[1])
G = json.load(open(folder / 'groups.json'))
recs = {}
for p in sorted(folder.glob('[0-9][0-9][0-9][0-9].npz')):
    gi = int(p.stem)
    recs[gi] = (G[gi], np.load(p))
base = {}
for gi, (g, d) in sorted(recs.items(), key=lambda kv: kv[1][0]['at']):
    if g['tier'] == 'base':
        base[g['target']] = d
out = {}
for sh in sorted({g['shutter'] for g, _ in recs.values() if g['tier'] != 'base'}):
    best = {}
    for gi, (g, d) in recs.items():
        if g['tier'] == 'base' or g['shutter'] != sh or g['target'] not in base:
            continue
        b = base[g['target']]
        spot = (b['clip_frac'] > 0) & (d['clip_frac'] == 0)
        for j, i in zip(*np.where(spot)):
            s1 = d['pair_cross'][j, i, 0]
            if (j, i) not in best or s1 > best[(j, i)][0]:
                best[(j, i)] = (s1, d['pair_cross'][j, i], d['pair_auto'][j, i] - d['pair_cross'][j, i], d['pair_level'][j, i], b['clip_frac'][j, i])
    if not best:
        continue
    S = np.array([v[1] for v in best.values()])
    N = np.array([v[2] for v in best.values()])
    L = np.array([v[3] for v in best.values()])
    C = np.array([v[4] for v in best.values()])
    out['%g s' % sh] = {'tiles': len(best), 'level_DN_median': float('%.4g' % np.median(L)),
                        'base_clipped_fraction_of_tile_median': float('%.3g' % np.median(C)),
                        'snr_median_B1_B2_B3': [float('%.3g' % np.median(S[:, b] / N[:, b])) for b in range(3)],
                        'snr_p25_p75_B2': [float('%.3g' % v) for v in np.percentile(S[:, 1] / N[:, 1], [25, 75])],
                        'wiener_kept_one_group_median_B1_B2_B3': [float('%.3g' % np.median(np.clip(S[:, b], 0, None) / (np.clip(S[:, b], 0, None) + N[:, b]))) for b in range(3)]}
json.dump(out, open(sys.argv[2], 'w'), indent=1)
print(json.dumps(out, indent=1))
