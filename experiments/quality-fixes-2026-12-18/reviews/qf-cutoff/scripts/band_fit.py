"""Review qf-cutoff: green's band end and the engine model's cutoff from `raw_band.py`'s tiles.

    python -I band_fit.py <spectra.npz> <out.json> [floor=0.30] [clip=15000]

Per tile the best-focus position is the round 1 adjacent pair (p, p+1) with the most cross power at 0.10-0.20
cycles/px (a band apart from the one measured). Tiles with a raw value at or over `clip` in either frame are
dropped. Of the rest, tiles are kept by their cross-power signal-to-noise at 0.10-0.20 (thresholds below). For the
kept tiles, per pair kind: the mean cross power per bin, its noise (mean auto power less cross), the signal-to-noise
per bin, the engine model's fitted cutoff (`fit_cutoff`, grid floor `floor`) and its cube-root zero; a bootstrap
over tiles; random subsets of 3, 5 and 9 tiles (the close-up's renders had 2.5 to 4.9 effective tiles of 9 usable);
the placebo pair's signal-to-noise (different tiles: must read zero).
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bandlib as bl  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
floor = float(sys.argv[3]) if len(sys.argv) > 3 else 0.30
clip = int(sys.argv[4]) if len(sys.argv) > 4 else 15000
d = np.load(src)
adj, rr, plc, maxes = d['adj'], d['rr'], d['plc'], d['maxes']
n, T = adj.shape[0], adj.shape[1]
SEL = slice(10, 20)


def snr_band(x, sl):
    c = x[..., 0, sl].mean(-1)
    nz = (0.5 * (x[..., 1, sl] + x[..., 2, sl]) - x[..., 0, sl]).mean(-1)
    return c / np.maximum(nz, 1e-30)


# Best position per tile from the adjacent pairs (p in 0..n-2), clipped pairs excluded.
adj_ok = (maxes[0, :-1] < clip) & (maxes[0, 1:] < clip)
pw = np.where(adj_ok, adj[:-1, :, 0, SEL].mean(-1), -np.inf)
best = np.argmax(pw, axis=0)
has = np.isfinite(pw[best, np.arange(T)])
sel_snr = snr_band(adj[best, np.arange(T)], SEL)
rr_ok = (maxes[0, best, np.arange(T)] < clip) & (maxes[1, best, np.arange(T)] < clip)


def summarise(x, idx, label, rng):
    m = x[idx].mean(0)
    cross = m[0]
    noise = 0.5 * (m[1] + m[2]) - cross
    snr = cross / np.maximum(noise, 1e-30)
    fc, alpha, res = bl.fit_cutoff(cross, floor=floor)
    cube = bl.cube_root_cutoff(cross, fc)
    eng = bl.fit_cutoff(cross, floor=0.40)
    boots = []
    for _ in range(100):
        b = rng.choice(idx, size=len(idx), replace=True)
        boots.append(bl.fit_cutoff(x[b, 0].mean(0), floor=floor)[0])
    subsets = {}
    for k in (3, 5, 9):
        if len(idx) < 2 * k:
            continue
        v = [bl.fit_cutoff(x[rng.choice(idx, size=k, replace=False), 0].mean(0), floor=floor)[0]
             for _ in range(60)]
        subsets[k] = {'median': float(np.median(v)), 'p10': float(np.percentile(v, 10)),
                      'p90': float(np.percentile(v, 90)), 'at_ceiling': int(sum(1 for z in v if z >= 0.892))}
    return {
        'label': label, 'tiles': int(len(idx)), 'fit_fc': fc, 'fit_alpha': alpha, 'fit_res': res,
        'engine_grid_fc': eng[0], 'cube_root': cube,
        'boot_p10_p50_p90': [float(np.percentile(boots, q)) for q in (10, 50, 90)],
        'subsets': subsets,
        'snr': {('%.3f' % c): round(float(s), 4) for c, s in zip(bl.CENTRES, snr) if 0.25 < c < 0.50},
        'cross': {('%.3f' % c): float(v) for c, v in zip(bl.CENTRES, cross) if 0.15 < c < 0.50},
    }


rng = np.random.default_rng(7)
report = {'source': src, 'floor': floor, 'clip': clip, 'tiles_total': int(T),
          'tiles_unclipped_with_best': int(has.sum()), 'runs': []}
for thr in (0.5, 1.0, 2.0):
    keep = np.where(has & (sel_snr >= thr))[0]
    keep_rr = np.where(has & rr_ok & (sel_snr >= thr))[0]
    xa = adj[best, np.arange(T)]
    xr = rr[best, np.arange(T)]
    xp = plc[best, np.arange(T)]
    for label, x, idx in (('adj', xa, keep), ('rr', xr, keep_rr), ('placebo', xp, keep_rr)):
        if len(idx) < 3:
            continue
        r = summarise(x, idx, label, rng)
        r['selection_snr_min'] = thr
        report['runs'].append(r)
        s = r['snr']
        print('thr %.1f %-8s tiles %4d fit %.3f (alpha %.2f; engine grid %.3f) cube-root %s boot %s subsets %s '
              'snr .305 %.3f .355 %.3f .395 %.3f .415 %.3f .435 %.3f .455 %.3f .475 %.3f' % (
                  thr, label, r['tiles'], r['fit_fc'], r['fit_alpha'], r['engine_grid_fc'],
                  None if r['cube_root'] is None else round(r['cube_root'], 3),
                  [round(v, 3) for v in r['boot_p10_p50_p90']],
                  {k: round(v['median'], 3) for k, v in r['subsets'].items()},
                  s['0.305'], s['0.355'], s['0.395'], s['0.415'], s['0.435'], s['0.455'], s['0.475']), flush=True)
json.dump(report, open(out, 'w'), indent=1)
