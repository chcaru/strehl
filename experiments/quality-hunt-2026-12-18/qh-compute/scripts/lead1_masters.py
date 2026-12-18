"""Lane qh-compute, lead 1 (and the gate reading of lead 4): the finished master's noise past the optical
cutoff, and what today's restoration delivers by tile class.

    python -I lead1_masters.py <restored master.tiff> <unrestored master.tiff> <dump.json> <fc R,G,B> <out.json>

Both masters are the same capture rendered by the same build, the second with STREHL_OPTICAL_RESTORE=off.
Tiles of 256 px on a grid. Classes, fixed before reading any result:
- ground: tile mean of the unrestored green under 0.005 x the 90th percentile of tile means (the edges
  lane's rule, fixes-2026-12-09/edges.md);
- the rest by the unrestored master's green "detail S/N", the power in 0.10-0.25 cycles/px over the power
  past 0.47 (where no optical signal remains at this lens state: the noise floor read in the same tile),
  in units of the ground tiles' median reading r0: smooth < 1.5, faint 1.5-5, middle 5-20, rich >= 20. Tiles with any sample within 5 % of the
  channel's maximum are dropped (pinned glints put harmonics past the cutoff); glinting tiles below that stay.
Readings per class and channel (median over tiles):
- share of the restored master's power in |f| >= 0.06 that lies past the channel's cutoff fc (and past
  1.07 fc, the band's end): what a stopband filter would remove, all of it noise if the cutoff is right;
- delivered amplitude gain restored / unrestored by band (0.06-0.15, 0.15-0.30, 0.30-fc, fc-0.5).
Controls: a plant of two sinusoids (0.30 and 0.95 fc, 1 % of the tile mean) added to a rich tile and the
stopband filter run on it, the retained amplitude read by projection; and white noise through the filter
(retained share equal to the area inside the passband).
"""
import json
import sys

import numpy as np
import tifffile

sys.path.insert(0, __file__.rsplit('\\', 1)[0] if '\\' in __file__ else '.')
import qhc  # noqa: E402

T = 256
RINGS = np.arange(0.0, 0.7 + 1e-9, 0.02)
rest_p, off_p, dump_p, fcs, out_p = sys.argv[1:6]
FC = [float(v) for v in fcs.split(',')]
rest = tifffile.imread(rest_p)[:, :, :3]
off = tifffile.imread(off_p)[:, :, :3]
assert rest.shape == off.shape, (rest.shape, off.shape)
H, W, _ = rest.shape
f = qhc.freq_grid(T, T)
win = qhc.hann2(T)
wn = (win ** 2).sum()
ys = range(0, H - T + 1, T)
xs = range(0, W - T + 1, T)
grid = [(y, x) for y in ys for x in xs]
gmean = np.array([float(off[y:y + T, x:x + T, 1].mean()) for y, x in grid])
p90 = np.percentile(gmean, 90)
hi = [float(off[:, :, c].max()) for c in range(3)]  # pinned: within 5 % of the channel's maximum


def p2(t):
    return np.abs(np.fft.fft2((t - t.mean()) * win)) ** 2 / wn


def bandpow(P, lo, hi_):
    m = (f >= lo) & (f < hi_)
    return float(P[m].sum())


tiles = []
for (y, x), m in zip(grid, gmean):
    to = off[y:y + T, x:x + T]
    clipped = any((to[:, :, c] > 0.95 * hi[c]).any() for c in range(3))
    Pg = p2(to[:, :, 1].astype(np.float64))
    snr = bandpow(Pg, 0.10, 0.25) / max(bandpow(Pg, 0.47, 0.71), 1e-30) * (
        ((f >= 0.47) & (f < 0.71)).sum() / ((f >= 0.10) & (f < 0.25)).sum())
    cls = 'ground' if m < 0.005 * p90 else 'textured'
    tiles.append({'y': y, 'x': x, 'mean_g': m, 'clipped': bool(clipped), 'snr': snr, 'cls': cls})
tex = [t for t in tiles if t['cls'] == 'textured' and not t['clipped'] and t['mean_g'] > 0]
# classes by detail S/N in units of the ground's own reading r0 (pure noise; the noise is not white, so a
# smooth tile reads r0, not 1). Thresholds fixed before any result: smooth < 1.5, faint 1.5-5, middle
# 5-20, rich >= 20.
r0 = float(np.median([t['snr'] for t in tiles if t['cls'] == 'ground' and not t['clipped']]))
for t in tex:
    v = t['snr'] / r0
    t['cls'] = 'smooth' if v < 1.5 else 'faint' if v < 5 else 'middle' if v < 20 else 'rich'
classes = ['ground', 'smooth', 'faint', 'middle', 'rich']
res = {'fc': FC, 'r0': r0, 'tiles': len(tiles), 'counts': {c: sum(1 for t in tiles if t['cls'] == c and not t['clipped'])
                                                  for c in classes}}
for c in classes:
    sel = [t for t in tiles if t['cls'] == c and not t['clipped']]
    if not sel:
        continue
    if len(sel) > 120:
        sel = [sel[i] for i in np.linspace(0, len(sel) - 1, 120).astype(int)]
    ring_gain = []
    ring_gain_c = {0: [], 2: []}
    rows = {ch: {'share_past_fc': [], 'share_past_1.07fc': [], 'gain': {k: [] for k in
                                                                           ('0.06-0.15', '0.15-0.30', '0.30-fc', 'fc-0.50')}}
            for ch in range(3)}
    for t in sel:
        y, x = t['y'], t['x']
        for ch in range(3):
            Pr = p2(rest[y:y + T, x:x + T, ch].astype(np.float64))
            Po = p2(off[y:y + T, x:x + T, ch].astype(np.float64))
            rg = np.sqrt(qhc.ring_mean(Pr, f, RINGS) / np.maximum(qhc.ring_mean(Po, f, RINGS), 1e-30))
            (ring_gain if ch == 1 else ring_gain_c[ch]).append(rg)
            fc = FC[ch]
            tot = bandpow(Pr, 0.06, 0.71)
            rows[ch]['share_past_fc'].append(bandpow(Pr, fc, 0.71) / tot)
            rows[ch]['share_past_1.07fc'].append(bandpow(Pr, 1.07 * fc, 0.71) / tot)
            for k, (lo, h2) in {'0.06-0.15': (0.06, 0.15), '0.15-0.30': (0.15, 0.30), '0.30-fc': (0.30, fc),
                                'fc-0.50': (fc, 0.50)}.items():
                rows[ch]['gain'][k].append(np.sqrt(bandpow(Pr, lo, h2) / max(bandpow(Po, lo, h2), 1e-30)))
    res[c] = {'RGB'[ch]: {'share_past_fc': float(np.median(r['share_past_fc'])),
                          'share_past_1.07fc': float(np.median(r['share_past_1.07fc'])),
                          'gain': {k: [float(np.percentile(v, q)) for q in (25, 50, 75)] for k, v in r['gain'].items()}}
              for ch, r in rows.items()}
    res[c]['n'] = len(sel)
    res[c]['green_ring_gain'] = {'centres': qhc.ring_centres(RINGS).tolist(),
                                 'median': np.nanmedian(ring_gain, axis=0).tolist(),
                                 'q25': np.nanpercentile(ring_gain, 25, axis=0).tolist(),
                                 'q75': np.nanpercentile(ring_gain, 75, axis=0).tolist()}
    res[c]['red_ring_gain'] = np.nanmedian(ring_gain_c[0], axis=0).tolist()
    res[c]['blue_ring_gain'] = np.nanmedian(ring_gain_c[2], axis=0).tolist()
    res[c]['snr_range'] = [float(min(t['snr'] for t in sel)), float(max(t['snr'] for t in sel))]
    res[c]['mean_g_median'] = float(np.median([t['mean_g'] for t in sel]))

# controls on the richest tile: the stopband filter keeps a planted sinusoid inside the band
rich = [t for t in tiles if t['cls'] == 'rich']
t = (rich or tex or tiles)[-1]
tile = rest[t['y']:t['y'] + T, t['x']:t['x'] + T, 1].astype(np.float64)
yy, xx = np.mgrid[0:T, 0:T]
ctrl = {}
for fr in (0.30, 0.95 * FC[1], 1.15 * FC[1]):
    ang = 0.3
    s = 0.01 * tile.mean() * np.cos(2 * np.pi * fr * (np.cos(ang) * xx + np.sin(ang) * yy))
    g = qhc.stopband(0.97 * FC[1], 1.07 * FC[1])
    out = qhc.radial_filter(tile + s, g) - qhc.radial_filter(tile, g)
    ctrl['plant %.3f cycles/px kept' % fr] = float((out * s).sum() / (s * s).sum())
rng = np.random.default_rng(3)
wn_ = rng.normal(size=(512, 512))
g = qhc.stopband(0.97 * FC[1], 1.07 * FC[1])
ctrl['white noise variance kept'] = float(qhc.radial_filter(wn_, g).var() / wn_.var())
res['controls'] = ctrl
res['class_tiles'] = {c: [(t['y'], t['x']) for t in tiles if t['cls'] == c and not t['clipped']][:400] for c in classes}
json.dump(res, open(out_p, 'w'), indent=1)
for c in classes:
    if c in res:
        print(c, res[c]['n'], 'snr', ['%.1f' % v for v in res[c]['snr_range']], 'mean_g %.4g' % res[c]['mean_g_median'])
        for ch in 'RGB':
            d = res[c][ch]
            print('  %s past fc %.3f past 1.07fc %.3f gain %s' % (ch, d['share_past_fc'], d['share_past_1.07fc'],
                  ' '.join('%s %.2f' % (k, v[1]) for k, v in d['gain'].items())))
print(ctrl)
