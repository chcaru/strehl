"""Fusion lane: does kappa (through-focus energy width over the level's typical width) separate glints
from body?

  python kappa_stats.py <raw name> <run.json> <kind> [--em-smooth 3]

Per tile at pyramid level 1: kappa over its median on body pixels; the share above 1.5 x and 2 x that median
among body pixels (election under 2 x the tile's median level) and among glint pixels (election above 4 x).
"""
import argparse
import json

import numpy as np

import core
import fz

ap = argparse.ArgumentParser()
ap.add_argument('name')
ap.add_argument('run')
ap.add_argument('kind')
ap.add_argument('--em-smooth', type=float, default=3.0)
ap.add_argument('--max', type=int, default=16)
a = ap.parse_args()
R = json.load(open(a.run))
root = fz.SCR / 'raw' / a.name
meta = json.load(open(root / 'tiles-meta.json'))
planes = sorted(int(p.stem) for p in (root / 'crops').glob('[0-9]*.npy') if '.part' not in p.name)
arrs = {k: np.load(root / 'crops' / ('%04d.npy' % k), mmap_mode='r') for k in planes}
s_ring = np.array(R['s_ring'])
s_ring = np.where(np.isfinite(s_ring), s_ring, np.nanmedian(s_ring))
s_level = core.level_widths_from_rings(s_ring)
tiles = [t for t, m in enumerate(meta) if m['kind'] == a.kind][:a.max]
acc = dict(med=[], body15=[], body20=[], glint15=[], glint20=[], nglint=[])
for t in tiles:
    rep = {k: [np.asarray(arrs[k][t, :, :, 0], float), np.asarray(arrs[k][t, :, :, 1], float)] for k in planes}
    tl = core.prepare(planes, rep, 10)
    if tl is None:
        continue
    ks = [k for k in tl.near if abs(k - tl.D) <= 8]
    sp, _ = core.spatial_estimates(tl, ks, s_level, em_smooth=a.em_smooth, want=())
    kap = sp['_kappa'][1]
    E = core.reduce(sum(sp['election']) / 2)
    c = slice(fz.M // 2, (fz.M + fz.T) // 2)
    kap, E = kap[c, c], E[c, c]
    med = np.median(E)
    body, glint = E < 2 * med, E > 4 * med
    km = np.median(kap[body & (kap > 0)])
    acc['med'].append(km)
    acc['body15'].append(np.mean(kap[body] > 1.5 * km))
    acc['body20'].append(np.mean(kap[body] > 2.0 * km))
    acc['nglint'].append(glint.mean())
    if glint.sum() > 20:
        acc['glint15'].append(np.mean(kap[glint] > 1.5 * km))
        acc['glint20'].append(np.mean(kap[glint] > 2.0 * km))
print('%s %s: %d tiles; kappa median on body %.2f; body share above 1.5x / 2x the median %.3f / %.3f; glint pixels %.4f of the area, of them above 1.5x / 2x %.3f / %.3f' % (
    a.name, a.kind, len(acc['med']), np.median(acc['med']), np.mean(acc['body15']), np.mean(acc['body20']), np.mean(acc['nglint']),
    np.mean(acc['glint15']) if acc['glint15'] else float('nan'), np.mean(acc['glint20']) if acc['glint20'] else float('nan')))
