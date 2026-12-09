"""E1 step (1): the measured gain of +2 stops at the same focus, from the reduced groups (the audit's shared
unit: two-green cross power per 256 px tile, B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px).

  python snr.py <reduce dir (rig/reduce.py on the E1 stack)> <out.json> [PEAK]

PEAK (default 0.5, the shared unit's glint rule): a tile's peak in the 0.4 s group must lie under PEAK x
the clip. On E1 no tile passes 0.5 (print-line glints near the clip in every unclipped tile), so the
record uses 0.75 (under the fusion's hand-over) and 0.95.

Per plane: the 0.4 s base group (T_hi) against the 1/10 s group (T_cal) of the same plane, the same tiles:
no clipped sample in either group and the tile's peak under PEAK x the clip in the 0.4 s group (the shared
unit's glint rule). Per tile and band: signal S = cross power, noise N = auto - cross (contrast units,
so the exposure scale cancels). Reported per band, over planes, medians over tiles:
  S ratio (0.4 s / 0.1 s: ~1 if the longer exposure keeps the detail; sway inside it would lower it),
  N ratio (the model: 1/4 for photon noise, more if read noise or excess counts),
  SNR gain = (S/N)_0.4 / (S/N)_0.1 (the model: 4 in power).
Tiles counted where the 1/10 s group's B1 signal is over 8 x its noise (textured, in or near focus).
Control: the same computation between the two greens' halves is not available per group, so the
placebo is the 1/10 s group against itself (ratio 1 exactly: mechanics) and the B1 S ratio (B1 has no
sway or noise sensitivity at these levels; it must read about 1).
"""
import json
import pathlib
import sys

import numpy as np

d = pathlib.Path(sys.argv[1])
PEAK = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5   # peak limit, fraction of the clip (0.4 s group)
G = json.load(open(d / 'groups.json'))
CLIP = 16383 - 512
rows = []
for gi, g in enumerate(G):
    g['i'] = gi
by_plane = {}
for g in G:
    by_plane.setdefault(g['plane'], []).append(g)
out = {'planes': {}, 'peak_limit': PEAK}
allS, allN, allG, allSelf = [], [], [], []
for p, gs in sorted(by_plane.items()):
    hi = [g for g in gs if abs(g['shutter'] - 0.4) < 1e-3]
    cal = [g for g in gs if abs(g['shutter'] - 0.1) < 1e-3]
    if not hi or not cal:
        continue
    H = np.load(d / ('%04d.npz' % hi[0]['i']))
    C = np.load(d / ('%04d.npz' % cal[0]['i']))
    ok = (H['clip_frac'] == 0) & (C['clip_frac'] == 0) & (H['pair_peak'] < PEAK * CLIP)
    Sh, Sc = H['pair_cross'], C['pair_cross']
    Nh, Nc = H['pair_auto'] - Sh, C['pair_auto'] - Sc
    tex = ok & (Sc[..., 0] > 8 * Nc[..., 0])
    n = int(tex.sum())
    rec = {'tiles': n, 'level_ratio_median': float(np.median(H['pair_level'][tex] / C['pair_level'][tex])) if n else None}
    if n >= 5:
        for b, nm in enumerate(('B1', 'B2', 'B3')):
            s = Sh[..., b][tex] / Sc[..., b][tex]
            nn = Nh[..., b][tex] / Nc[..., b][tex]
            snr = (Sh[..., b][tex] / Nh[..., b][tex]) / (Sc[..., b][tex] / Nc[..., b][tex])
            rec[nm] = {'S_ratio_median': float(np.median(s)), 'S_ratio_pooled': float(Sh[..., b][tex].sum() / Sc[..., b][tex].sum()),
                       'N_ratio_median': float(np.median(nn)), 'SNR_gain_median': float(np.median(snr)),
                       'SNR_one_group_0.1s_median': float(np.median(Sc[..., b][tex] / Nc[..., b][tex]))}
        allS.append([Sh[..., b][tex].sum() for b in range(3)] + [Sc[..., b][tex].sum() for b in range(3)])
        allN.append([Nh[..., b][tex].sum() for b in range(3)] + [Nc[..., b][tex].sum() for b in range(3)])
    out['planes'][p] = rec
S = np.array(allS).reshape(-1, 6)
N = np.array(allN).reshape(-1, 6)
out['pooled'] = {nm: {'S_ratio': float(S[:, b].sum() / S[:, 3 + b].sum()), 'N_ratio': float(N[:, b].sum() / N[:, 3 + b].sum()),
                      'SNR_gain': float((S[:, b].sum() / N[:, b].sum()) / (S[:, 3 + b].sum() / N[:, 3 + b].sum()))}
                 for b, nm in enumerate(('B1', 'B2', 'B3'))}
json.dump(out, open(sys.argv[2], 'w'), indent=1)
for p, r in out['planes'].items():
    print(p, r['tiles'], r.get('level_ratio_median'), {k: {kk: round(vv, 3) for kk, vv in v.items()} for k, v in r.items() if k.startswith('B')})
print('pooled', json.dumps(out['pooled']))
