"""Fusion lane: where the one-surface model fails. Estimators on chosen tiles (glint tiles by default), with
level statistics against the election and native crops under one display transform.

  python glints.py <raw name> <run.json> [--tiles 18,19] [--kind glint] [--em-smooth 3] [--crops 4]

Per tile and estimator (mean of the two site estimates, central 256 px):
  p50, p99, p99.9 and maximum over the election's; mean of the pixels the election puts under its 10th
  percentile, minus the election's there, over the election's median (dark lift, signed); rms of the difference from the election over the election's
  rms contrast; kappa shares on the fine levels.
Crops: C:/strehl-scratch/frontier/shared/fusion/<name>-t<tile>-<estimator>.png, 384 px native, display
value = (linear / white)^(1 / 2.2) with white = 1.25 x the election's 99.5th percentile of that tile, the
same for every estimator of a tile; '-diff' crops are (estimator - election) x 4 / white + 0.5.
"""
import argparse
import json
import pathlib

import numpy as np
from PIL import Image

import core
import fz

ap = argparse.ArgumentParser()
ap.add_argument('name')
ap.add_argument('run')
ap.add_argument('--tiles', default='')
ap.add_argument('--kind', default='glint')
ap.add_argument('--em-smooth', type=float, default=3.0)
ap.add_argument('--crops', type=int, default=4)
ap.add_argument('--cap', type=float, default=8.0)
ap.add_argument('--lag', type=int, default=10)
ap.add_argument('--out', default='')
a = ap.parse_args()

R = json.load(open(a.run))
root = fz.SCR / 'raw' / a.name
meta = json.load(open(root / 'tiles-meta.json'))
planes = sorted(int(p.stem) for p in (root / 'crops').glob('[0-9]*.npy') if '.part' not in p.name)
arrs = {k: np.load(root / 'crops' / ('%04d.npy' % k), mmap_mode='r') for k in planes}
s_ring = np.array(R['s_ring'])
s_ring = np.where(np.isfinite(s_ring), s_ring, np.nanmedian(s_ring))
s_level = core.level_widths_from_rings(s_ring)
tiles = [int(v) for v in a.tiles.split(',')] if a.tiles else [t for t, m in enumerate(meta) if m['kind'] == a.kind]
shared = pathlib.Path('C:/strehl-scratch/frontier/shared/fusion')
shared.mkdir(parents=True, exist_ok=True)
c = slice(fz.M, fz.M + fz.T)
LABELS = ['election', 'election p=1 on fine levels', 'energy-matched', 'energy-matched, checked', 'matched']
EXTRA = ['energy-matched, gain-matched', 'matched, gain-matched']
rows = []
for n, t in enumerate(tiles):
    rep = {k: [np.asarray(arrs[k][t, :, :, 0], float), np.asarray(arrs[k][t, :, :, 1], float)] for k in planes}
    tl = core.prepare(planes, rep, a.lag)
    if tl is None:
        print('tile', t, 'skipped')
        continue
    ks = [k for k in tl.near if abs(k - tl.D) <= a.cap]
    sp, Dh = core.spatial_estimates(tl, ks, s_level, em_smooth=a.em_smooth, kappa_ref=R.get('kappa_ref'))
    kap = sp.pop('_kappa')
    sp.pop('_kappa_med')
    img = {lb: sum(sp[lb]) / 2 for lb in LABELS}
    img['nearest plane'] = sum(tl.img[tl.kref]) / 2
    # the energy-matched estimate brought to the election's amplitude level by level (one gain per fine level
    # and tile, the projection of the election's level on the estimate's): what a band gain or the optical
    # restoration's measured blend transfer does in the pipeline. Shown so that crops compare at one contrast.
    for src, dst in (('energy-matched', 'energy-matched, gain-matched'), ('matched', 'matched, gain-matched')):
        le, be = core.lap(img['election'], 3)
        lm, bm = core.lap(img[src], 3)
        gains = []
        for lev in range(3):
            cc = slice(fz.M >> lev, (fz.M + fz.T) >> lev)
            g = float((le[lev][cc, cc] * lm[lev][cc, cc]).sum() / (lm[lev][cc, cc] ** 2).sum())
            gains.append(g)
            lm[lev] = g * lm[lev]
        img[dst] = core.collapse(lm, bm)
        print('    %s: level gains to the election %s' % (src, fz.fmt(gains)), flush=True)
    E = img['election'][c, c]
    dark = E <= np.percentile(E, 10)
    row = dict(tile=t, D=tl.D, level=tl.level, depth_spread=float(np.percentile(Dh, 95) - np.percentile(Dh, 5)),
               kappa_share=[float(np.mean(kv > 1.8)) for kv in kap], kappa_median=[float(np.median(kv)) for kv in kap], est={})
    for lb in LABELS + EXTRA + ['nearest plane']:
        v = img[lb][c, c]
        row['est'][lb] = dict(p50=float(np.percentile(v, 50) / np.percentile(E, 50)), p99=float(np.percentile(v, 99) / np.percentile(E, 99)),
                              p999=float(np.percentile(v, 99.9) / np.percentile(E, 99.9)), max=float(v.max() / E.max()),
                              dark=float((v[dark].mean() - E[dark].mean()) / np.percentile(E, 50)), neg=float(np.mean(v < 0)),
                              diff=float(np.sqrt(np.mean((v - E) ** 2)) / E.std()))
    # layer boundaries: where the level-1 through-focus energy is at least 1.3 x as wide as the tile's median
    # (dilated by 4 px), the detail (levels 0 + 1, rms) each gain-matched estimate keeps against the election
    zone = np.kron(core.blur5(core.blur5(kap[1])) > 1.3, np.ones((2, 2))) > 0
    from scipy import ndimage as _nd
    zone = _nd.binary_dilation(zone, iterations=4)[c, c]
    le, _b = core.lap(img['election'], 2)
    fine_e = (le[0] + core.expand(le[1], le[0].shape))[c, c]
    row['zone_share'] = float(zone.mean())
    row['zone_detail'] = {}
    for lb in EXTRA + ['energy-matched', 'election p=1 on fine levels']:
        lm, _b = core.lap(img[lb], 2)
        fine_m = (lm[0] + core.expand(lm[1], lm[0].shape))[c, c]
        if zone.sum() > 200 and (~zone).sum() > 200:
            row['zone_detail'][lb] = [float(fine_m[zone].std() / fine_e[zone].std()), float(fine_m[~zone].std() / fine_e[~zone].std())]
    print('    layer-boundary zone %.3f of the tile; detail kept against the election inside / outside the zone: %s' % (
        row['zone_share'], '; '.join('%s %.3f / %.3f' % (k, v[0], v[1]) for k, v in row['zone_detail'].items())), flush=True)
    rows.append(row)
    print('tile %d D %.1f level %.0f depth spread (p5-p95) %.1f planes; kappa > 1.8 share on levels 0/1/2 %s' % (
        t, tl.D, tl.level, row['depth_spread'], fz.fmt(row['kappa_share'])), flush=True)
    for lb in LABELS + EXTRA + ['nearest plane']:
        e = row['est'][lb]
        print('    %-30s p50 %.3f p99 %.3f p99.9 %.3f max %.3f  dark %.3f  below zero %.4f  diff rms %.3f' % (
            lb, e['p50'], e['p99'], e['p999'], e['max'], e['dark'], e['neg'], e['diff']), flush=True)
    if n < a.crops:
        white = 1.25 * np.percentile(E, 99.5)
        for lb in LABELS + EXTRA + ['nearest plane']:
            d = np.clip(img[lb] / white, 0, 1) ** (1 / 2.2)
            Image.fromarray((d * 255 + 0.5).astype(np.uint8)).save(shared / ('%s-t%02d-%s.png' % (a.name, t, lb.replace(' ', '-').replace(',', '').replace('=', ''))))
            if lb not in ('election', 'nearest plane'):
                dd = np.clip((img[lb] - img['election']) * 4 / white + 0.5, 0, 1)
                Image.fromarray((dd * 255 + 0.5).astype(np.uint8)).save(shared / ('%s-t%02d-%s-diff.png' % (a.name, t, lb.replace(' ', '-').replace(',', '').replace('=', ''))))
        kk = np.clip(kap[1] / 3.0, 0, 1)
        Image.fromarray((np.kron(kk, np.ones((2, 2))) * 255 + 0.5).astype(np.uint8)).save(shared / ('%s-t%02d-kappa-level1.png' % (a.name, t)))
        dm = np.clip((Dh - (tl.D - 8)) / 16.0, 0, 1)
        Image.fromarray((np.kron(dm, np.ones((2, 2))) * 255 + 0.5).astype(np.uint8)).save(shared / ('%s-t%02d-depth.png' % (a.name, t)))

print('\nMedian over %d tiles' % len(rows))
for lb in LABELS + EXTRA + ['nearest plane']:
    print('    %-30s p50 %.3f p99 %.3f p99.9 %.3f max %.3f  dark %.3f  diff rms %.3f' % (
        lb, *[float(np.median([r['est'][lb][q] for r in rows])) for q in ('p50', 'p99', 'p999', 'max', 'dark', 'diff')]))
print('    kappa > 1.8 share, levels 0/1/2, median over tiles: %s' % fz.fmt(np.median([r['kappa_share'] for r in rows], 0)))
if a.out:
    json.dump(rows, open(a.out, 'w'), indent=1)
