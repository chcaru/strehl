"""Fusion lane controls on real data: flat ground, and a tile from elsewhere.

  python ground.py <raw name> <run.json>

Ground tiles (the darkest tiles of the frame): every estimator must read no signal (cross spectrum of its two
site estimates over their noise, expected 0 with a spread of about 1 / sqrt(bins)), and its noise against one
plane's must equal what its weights predict (matched filter about a fixed depth: 1 / sum h^2).
Elsewhere placebo: the cross spectrum of estimate A of one subject tile with estimate B of ANOTHER tile must
read no signal.
"""
import json
import sys

import numpy as np

import core
import fz

name, runp = sys.argv[1], sys.argv[2]
R = json.load(open(runp))
root = fz.SCR / 'raw' / name
meta = json.load(open(root / 'tiles-meta.json'))
planes = sorted(int(p.stem) for p in (root / 'crops').glob('[0-9]*.npy') if '.part' not in p.name)
arrs = {k: np.load(root / 'crops' / ('%04d.npy' % k), mmap_mode='r') for k in planes}
s_ring = np.array(R['s_ring'])
s_band = np.array(R['s_band'])
s_level = core.level_widths_from_rings(s_ring)
ground = [t for t, m in enumerate(meta) if m['kind'] == 'ground']
mid = planes[len(planes) // 2]
D = mid + 0.3
ks = [k for k in planes if abs(k - D) <= R['cap']]

acc = {}
for t in ground:
    tl = core.Tile()
    tl.img = {k: [np.asarray(arrs[k][t, :, :, 0], float), np.asarray(arrs[k][t, :, :, 1], float)] for k in ks}
    c = slice(fz.M, fz.M + fz.T)
    level = float(np.mean([sum(tl.img[k])[c, c].mean() / 2 for k in ks]))
    norm = max(abs(level), 1.0)
    tl.nrep, tl.step, tl.near, tl.D, tl.level = 2, 1, ks, D, norm
    tl.F = {k: [fz.spec(r, norm) for r in tl.img[k]] for k in ks}
    est = core.fft_estimates(tl, ks, D, s_ring, s_band, R['cap'])
    sp, _ = core.spatial_estimates(tl, ks, s_level, em_smooth=3.0)
    sp.pop('_kappa')
    sp.pop('_kappa_med')
    for label, imgs in sp.items():
        est['pyramid ' + label] = [fz.spec(im, norm) for im in imgs]
    for label, (FA, FB) in est.items():
        sig, noi = fz.snr_from_pair(FA, FB)
        a = acc.setdefault(label, [np.zeros(fz.NR), np.zeros(fz.NR)])
        a[0] += sig
        a[1] += noi
    print('ground tile', t, 'level %.2f DN' % level, flush=True)

j = np.array(ks, float) - D
pred = [float(np.mean([1 / np.exp(-j ** 2 / s ** 2).sum() for s in s_ring[core.RB == b]])) for b in range(3)]
print('\nFlat ground, %d tiles, planes %d..%d. signal / noise per band (expected 0); noise over the nearest plane' % (len(ground), ks[0], ks[-1]))
ref = fz.band_sum(acc['nearest plane'][1])
for label, (s, n) in acc.items():
    print('  %-44s signal/noise %s    noise rel %s' % (label, fz.fmt(fz.band_sum(s) / fz.band_sum(n), '%+.3f'), fz.fmt(fz.band_sum(n) / ref)))
print('  predicted noise rel of the matched filter (ring widths), 1 / sum h^2: %s; mean of %d planes: %.3f' % (fz.fmt(pred), len(ks), 1 / len(ks)))

# elsewhere placebo on subject tiles
subj = [t['t'] for t in R['tiles']][:12]
by = {t['t']: t for t in R['tiles']}
Fs = {}
for t in subj:
    k = by[t]['kref']
    lvl = by[t]['level']
    Fs[t] = [fz.spec(np.asarray(arrs[k][t, :, :, r], float), lvl) for r in (0, 1)]
same = np.zeros(fz.NR)
other = np.zeros(fz.NR)
auto = np.zeros(fz.NR)
for i, t in enumerate(subj):
    u = subj[(i + 1) % len(subj)]
    same += fz.cross(Fs[t][0], Fs[t][1])
    other += fz.cross(Fs[t][0], Fs[u][1])
    auto += 0.5 * (fz.ring_sum(np.abs(Fs[t][0]) ** 2) + fz.ring_sum(np.abs(Fs[u][1]) ** 2))
print('\nElsewhere placebo, %d subject tiles: cross power with ANOTHER tile over the cross power with the same tile, per band: %s' % (
    len(subj), fz.fmt(fz.band_sum(other) / fz.band_sum(same), '%+.4f')))
