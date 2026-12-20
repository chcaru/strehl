"""qf-chroma: whole-frame audit, both ways (record line 6).

    python audit.py --default <master> --raw <master> --arm <name>=<master> --log <render log> --out <prefix>
                    [--tile 256]

Strips of the whole master, each tile of `--tile` px measured on the raw arm's classes (chromalib.classes)
for the default arm and the switched-on arm:
- lent: dark-side chroma against the raw arm (sum of chroma over sum of raw chroma);
- kept: bright-side chroma against the raw arm;
- noise: colour noise (OKLab a, b minus the 5 x 5 mean, rms, x100) on the lit class away from edges
  (lit, not bright or dark side), and on the bright side;
- speckle: lit pixels whose OKLab chroma differs from its 3 x 3 median by more than 4 (two JNDs, x100);
- zipper: mean square of the a, b second difference [1, -2, 1] across rows and columns, on edge pixels
  (bright or dark side), the alternating pattern a zipper leaves;
- false colour: on lit pixels of fine detail (|grad ln G| over 0.5 per px) where the raw arm's 5 x 5 mean
  chroma is under 3 (near grey), the share whose chroma is over 6 (three JNDs).
Writes <prefix>-tiles.csv and prints the frame totals and the tiles that moved most each way.
"""
import argparse
import csv

import numpy as np
import tifffile
from scipy import ndimage as ndi

import chromalib as L

ap = argparse.ArgumentParser()
ap.add_argument('--default', required=True)
ap.add_argument('--raw', required=True)
ap.add_argument('--arm', required=True)
ap.add_argument('--log', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--tile', type=int, default=256)
a = ap.parse_args()
arm_name, arm_path = a.arm.split('=', 1)
white, black = L.baseline(a.raw)
c = L.cam_from_out(a.log)
H, W = L.shape(a.raw)[:2]
T = a.tile
PAD = 8
mm = {k: tifffile.memmap(p, mode='r') for k, p in (('raw', a.raw), ('default', a.default), ('arm', arm_path))}
for k, v in mm.items():
    assert v.shape == mm['raw'].shape, (k, v.shape)
rows = []
tot = {}


def acc(key, v):
    tot[key] = tot.get(key, 0.0) + float(v)


for ty in range(0, H, T):
    y0, y1 = max(ty - PAD, 0), min(ty + T + PAD, H)
    strip = {k: np.asarray(v[y0:y1]).astype(np.float64) for k, v in mm.items()}
    cam = strip['raw'] @ c.T
    cl = L.classes(strip['raw'], cam, white, black)
    labs = {k: L.oklab(v) for k, v in strip.items()}
    chroma = {k: np.hypot(l[..., 1], l[..., 2]) * 100 for k, l in labs.items()}
    hpab = {k: (L.hp(l[..., 1]) * 100, L.hp(l[..., 2]) * 100) for k, l in labs.items()}
    spk = {k: np.abs(ch - ndi.median_filter(ch, 3, mode='nearest')) > 4 for k, ch in chroma.items()}
    zz = {}
    for k, l in labs.items():
        e = 0
        for ch in (1, 2):
            p = l[..., ch] * 100
            e = e + ndi.convolve1d(p, [1, -2, 1], axis=0, mode='nearest') ** 2 \
                + ndi.convolve1d(p, [1, -2, 1], axis=1, mode='nearest') ** 2
        zz[k] = e
    lg = np.log(np.maximum(cam[..., 1], 1e-6))
    grad = np.hypot(*np.gradient(lg))
    raw_mean_ch = L.box(chroma['raw'], 2)
    edge = cl['bright'] | cl['dark']
    smooth_lit = cl['lit'] & ~ndi.binary_dilation(edge, np.ones((5, 5), bool))
    fine = cl['lit'] & (grad > 0.5) & (raw_mean_ch < 3)
    for tx in range(0, W, T):
        sy = slice(ty - y0, ty - y0 + min(T, H - ty))
        sx = slice(tx, min(tx + T, W))
        m = {k: v[sy, sx] for k, v in cl.items()}
        m['smooth_lit'], m['edge'], m['fine'] = smooth_lit[sy, sx], edge[sy, sx], fine[sy, sx]
        row = {'x': tx, 'y': ty}
        for k in ('raw', 'default', 'arm'):
            ch = chroma[k][sy, sx]
            row['dark_ch_' + k] = ch[m['dark']].sum()
            row['bright_ch_' + k] = ch[m['bright']].sum()
            for cls in ('smooth_lit', 'bright'):
                mk = m[cls]
                row['%s_n' % cls] = int(mk.sum())
                row['%s_var_%s' % (cls, k)] = (hpab[k][0][sy, sx][mk] ** 2).sum() + (hpab[k][1][sy, sx][mk] ** 2).sum()
            row['speckle_' + k] = int((spk[k][sy, sx] & m['lit']).sum())
            row['zip_' + k] = zz[k][sy, sx][m['edge']].sum()
            row['false_' + k] = int((chroma[k][sy, sx][m['fine']] > 6).sum())
        row['dark_n'], row['bright_n'] = int(m['dark'].sum()), int(m['bright'].sum())
        row['lit_n'], row['edge_n'], row['fine_n'] = int(m['lit'].sum()), int(m['edge'].sum()), int(m['fine'].sum())
        rows.append(row)
        for kk, vv in row.items():
            if kk not in ('x', 'y'):
                acc(kk, vv)
    print('rows %d of %d' % (min(ty + T, H), H), flush=True)

with open(a.out + '-tiles.csv', 'w', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    wr.writeheader()
    wr.writerows(rows)


def ratio(n, d):
    return n / d if d else float('nan')


print('\nWHOLE FRAME %s (%d x %d), arm %s against the default and the raw arm' % (arm_path, W, H, arm_name))
print('  dark side  %9d px: lent chroma against raw  default x%.3f  %s x%.3f' % (
    tot['dark_n'], ratio(tot['dark_ch_default'], tot['dark_ch_raw']), arm_name, ratio(tot['dark_ch_arm'], tot['dark_ch_raw'])))
print('  bright side%9d px: kept chroma against raw  default x%.3f  %s x%.3f' % (
    tot['bright_n'], ratio(tot['bright_ch_default'], tot['bright_ch_raw']), arm_name, ratio(tot['bright_ch_arm'], tot['bright_ch_raw'])))
for cls in ('smooth_lit', 'bright'):
    n = 2 * tot['%s_n' % cls]
    r_ = {k: np.sqrt(tot['%s_var_%s' % (cls, k)] / n) for k in ('raw', 'default', 'arm')}
    print('  colour noise, %-10s %9d px: raw %.3f default %.3f %s %.3f (x%.3f of the default)' % (
        cls, n // 2, r_['raw'], r_['default'], arm_name, r_['arm'], r_['arm'] / r_['default']))
for key, what in (('speckle', 'speckle px (lit)'), ('zip', 'zipper energy (edges)'), ('false', 'false colour px (fine, grey)')):
    print('  %-28s raw %.4g default %.4g %s %.4g (x%.3f of the default)' % (
        what, tot[key + '_raw'], tot[key + '_default'], arm_name, tot[key + '_arm'],
        ratio(tot[key + '_arm'], tot[key + '_default'])))


def show(title, key, rows_, n=6):
    print('\n  %s' % title)
    for r in rows_[:n]:
        print('    tile (%5d, %5d): %s' % (r['x'], r['y'], key(r)))


def noise_ratio(r, cls='smooth_lit'):
    return np.sqrt(r['%s_var_arm' % cls] / max(r['%s_var_default' % cls], 1e-12))


big = [r for r in rows if r['smooth_lit_n'] >= 2000]
show('noise rose most (lit, away from edges; tiles with 2000 px or more)',
     lambda r: 'x%.3f (default %.3f, %d px)' % (noise_ratio(r), np.sqrt(r['smooth_lit_var_default'] / (2 * r['smooth_lit_n'])), r['smooth_lit_n']),
     sorted(big, key=lambda r: -noise_ratio(r)))
bb = [r for r in rows if r['bright_n'] >= 300]
show('bright-side noise rose most (300 px or more)', lambda r: 'x%.3f (%d px)' % (noise_ratio(r, 'bright'), r['bright_n']),
     sorted(bb, key=lambda r: -noise_ratio(r, 'bright')))
show('speckle rose most', lambda r: '%d -> %d (raw %d)' % (r['speckle_default'], r['speckle_arm'], r['speckle_raw']),
     sorted(rows, key=lambda r: -(r['speckle_arm'] - r['speckle_default'])))
show('zipper rose most', lambda r: 'x%.3f (%d edge px)' % (ratio(r['zip_arm'], r['zip_default']), r['edge_n']),
     sorted([r for r in rows if r['edge_n'] >= 300], key=lambda r: -ratio(r['zip_arm'], r['zip_default'])))
show('false colour rose most', lambda r: '%d -> %d (raw %d, %d fine px)' % (r['false_default'], r['false_arm'], r['false_raw'], r['fine_n']),
     sorted(rows, key=lambda r: -(r['false_arm'] - r['false_default'])))
dk = [r for r in rows if r['dark_n'] >= 300]
show('lent colour fell most (dark side, 300 px or more)',
     lambda r: 'x%.3f -> x%.3f (%d px)' % (ratio(r['dark_ch_default'], r['dark_ch_raw']), ratio(r['dark_ch_arm'], r['dark_ch_raw']), r['dark_n']),
     sorted(dk, key=lambda r: ratio(r['dark_ch_arm'], r['dark_ch_raw']) - ratio(r['dark_ch_default'], r['dark_ch_raw'])))
show('lent colour rose most (dark side, 300 px or more)',
     lambda r: 'x%.3f -> x%.3f (%d px)' % (ratio(r['dark_ch_default'], r['dark_ch_raw']), ratio(r['dark_ch_arm'], r['dark_ch_raw']), r['dark_n']),
     sorted(dk, key=lambda r: -(ratio(r['dark_ch_arm'], r['dark_ch_raw']) - ratio(r['dark_ch_default'], r['dark_ch_raw']))))
