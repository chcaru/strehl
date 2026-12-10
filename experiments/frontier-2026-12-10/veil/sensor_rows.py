"""Veil lane, part 2: row offsets, and the columns beyond the crop at the right of the RAW.

  python sensor_rows.py <capture folder> <out.json> [--frames 1,2,...] [--scratch DIR]

RESULT FIRST, because the names in this file say otherwise: the columns this script calls "masked"
(9536..9599 of rawpy's 6376 x 9600 raw; the active area is columns 32..9535, rows 20..6355) are NOT
masked photosites. They read near black in the first lit frame looked at only because that scene's
right side is the black ground; columns 9496..9535 inside the crop read the same. In lamp-off frames
they equal the active area's mean to 0.01 DN, and their row means carry about 0.6 DN of row noise
of their own that does not follow the active rows (correlation 0.2). The A7CR RAW has no optical
black to calibrate against. The "masked" names are kept so the saved JSON keys stay readable.

The script reads the full raw (copied inside the rawpy context) of the named frames (1-based order
of the folder's events; default all) and reports per frame
  margin level     mean of columns 9536..9599 less 512, and by eight-column block from 9520
  active level     mean of the active area less 512
and per pair of frames of one exposure class (frame j minus frame i, so fixed pattern drops out)
  row offsets      standard deviation over rows of the mean of: the margin columns, the left and
                   right halves of the active area, the even and odd columns; and the correlations
                   between them. A row offset common to the whole physical row shows as a
                   correlation near 1 between the halves. Frame i's margin against frame j's rows is
                   the placebo (expected 0). Use lamp-off frames: in lit frames a change of lamp
                   colour between the two frames alternates with the row's CFA colours and reads as
                   row structure.
and per lit frame
  margin on signal regression over rows of the margin's row mean on the active row mean and on the
                   mean of the last 256 active columns, raw and with a 257-row running median
                   removed.
"""
import argparse
import collections
import itertools
import json
import pathlib
import subprocess
import sys

import numpy as np
import rawpy
from scipy.ndimage import median_filter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import common  # noqa: E402

TOP, LEFT, H, W = 20, 32, 6336, 9504
M0, M1 = 9536, 9600

ap = argparse.ArgumentParser()
ap.add_argument('folder')
ap.add_argument('out')
ap.add_argument('--frames', default=None)
ap.add_argument('--scratch', default='C:/strehl-scratch/frontier/veil/tmp-rows')
a = ap.parse_args()
scratch = pathlib.Path(a.scratch)
scratch.mkdir(parents=True, exist_ok=True)


def full(folder, name):
    src = pathlib.Path(folder) / name
    made = False
    if not src.exists():
        arch = pathlib.Path(folder) / (name + '.straw')
        subprocess.run([str(common.ARCHIVE), 'restore', str(arch), '--output-dir', str(scratch)], check=True, capture_output=True)
        src = scratch / name
        made = True
    try:
        with rawpy.imread(str(src)) as raw:
            img = raw.raw_image.copy()
    finally:
        if made:
            src.unlink()
    return img.astype(np.float32) - 512.0


def rows_of(img):
    act = img[TOP:TOP + H, LEFT:LEFT + W]
    r = {'masked': img[TOP:TOP + H, M0:M1].mean(1), 'masked_a': img[TOP:TOP + H, M0:M0 + 32].mean(1), 'masked_b': img[TOP:TOP + H, M0 + 32:M1].mean(1),
         'left': act[:, :W // 2].mean(1), 'right': act[:, W // 2:].mean(1), 'all': act.mean(1), 'edge': act[:, W - 256:].mean(1),
         'even_cols': act[:, 0::2].mean(1), 'odd_cols': act[:, 1::2].mean(1)}
    return {k: v.astype(np.float64) for k, v in r.items()}


def hp(v, n=257):
    return v - median_filter(v, size=n, mode='nearest')


groups = common.groups(a.folder)
order = [(g, name) for g in groups for name in g['files']]
want = [int(x) for x in a.frames.split(',')] if a.frames else list(range(1, len(order) + 1))
frames = []
for i in want:
    g, name = order[i - 1]
    img = full(a.folder, name)
    rec = {'frame': i, 'name': name, 'iso': g['iso'], 'shutter': round(g['shutter'], 4), 'rows': rows_of(img),
           'masked_level': float(img[TOP:TOP + H, M0:M1].mean()), 'active_level': float(img[TOP:TOP + H, LEFT:LEFT + W].mean()),
           'masked_blocks': [float(img[TOP:TOP + H, c:c + 8].mean()) for c in range(M0 - 16, M1, 8)],
           'masked_sd': float(img[TOP:TOP + H, M0:M1].std())}
    frames.append(rec)
    print('frame %2d ISO %d %g s: active %.2f DN, masked %.3f DN (sd %.2f); 8-column blocks from 9520: %s'
          % (i, g['iso'], rec['shutter'], rec['active_level'], rec['masked_level'], rec['masked_sd'], ' '.join('%.2f' % v for v in rec['masked_blocks'])))
    del img

result = {'frames': [{k: v for k, v in f.items() if k != 'rows'} for f in frames], 'pairs': [], 'lit': []}
classes = collections.defaultdict(list)
for f in frames:
    classes[(f['iso'], f['shutter'])].append(f)


def corr(x, y):
    x, y = x - x.mean(), y - y.mean()
    return float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum()))


for key, fs in sorted(classes.items()):
    for fi, fj in itertools.combinations(fs, 2):
        d = {k: hp(fj['rows'][k] - fi['rows'][k], 65) for k in fi['rows']}
        sd = {k: float(v.std() / np.sqrt(2)) for k, v in d.items()}
        # row parity classes (R/G1 rows and G2/B rows)
        row = {'iso': key[0], 'shutter': key[1], 'i': fi['frame'], 'j': fj['frame'], 'sd': sd,
               'left_right': corr(d['left'], d['right']), 'even_odd_cols': corr(d['even_cols'], d['odd_cols']),
               'masked_all': corr(d['masked'], d['all']), 'masked_a_b': corr(d['masked_a'], d['masked_b']),
               'adjacent_rows': corr(d['all'][:-1], d['all'][1:]), 'two_rows': corr(d['all'][:-2], d['all'][2:]),
               'placebo_masked_i_all_j': corr(hp(fi['rows']['masked'], 65)[::-1], d['all'])}
        # regression of the active row offset on the masked row mean
        m, y = d['masked'] - d['masked'].mean(), d['all'] - d['all'].mean()
        row['slope_all_on_masked'] = float((m * y).sum() / (m * m).sum())
        row['residual_sd_after_masked'] = float((y - row['slope_all_on_masked'] * m).std() / np.sqrt(2))
        row['residual_sd_left_after_right'] = float((d['left'] - d['right']).std() / 2)
        result['pairs'].append(row)
        print('  pair %d-%d (ISO %d %g s): row sd per frame: active %.4f left %.4f right %.4f masked %.4f DN; corr left/right %.3f, even/odd columns %.3f, masked/active %.3f, masked a/b %.3f, adjacent rows %.3f, two rows %.3f; placebo %.3f; active on masked slope %.3f, residual %.4f'
              % (fi['frame'], fj['frame'], key[0], key[1], sd['all'], sd['left'], sd['right'], sd['masked'], row['left_right'], row['even_odd_cols'],
                 row['masked_all'], row['masked_a_b'], row['adjacent_rows'], row['two_rows'], row['placebo_masked_i_all_j'], row['slope_all_on_masked'],
                 row['residual_sd_after_masked']))
for f in frames:
    if f['active_level'] < 20:
        continue
    r = f['rows']
    out = {'frame': f['frame']}
    for tag, fn in (('raw', lambda v: v - v.mean()), ('highpass', hp)):
        m, s, e = fn(r['masked']), fn(r['all']), fn(r['edge'])
        A = np.stack([s, e], 1)
        coef, *_ = np.linalg.lstsq(A, m, rcond=None)
        only_s = float((s * m).sum() / (s * s).sum())
        only_e = float((e * m).sum() / (e * e).sum())
        out[tag] = {'slope_row_mean': float(coef[0]), 'slope_edge': float(coef[1]), 'only_row_mean': only_s, 'only_edge': only_e,
                    'corr_row_mean': corr(m, s), 'corr_edge': corr(m, e), 'sd_masked': float(m.std()), 'sd_row_mean': float(s.std()), 'sd_edge': float(e.std())}
    out['masked_over_active'] = f['masked_level'] / f['active_level']
    result['lit'].append(out)
    print('  lit frame %d: masked / active %.5f; masked row mean on [row mean, edge 256]: raw slopes %.5f %.5f (alone %.5f r %.3f; %.5f r %.3f); high-passed %.5f %.5f (alone %.5f r %.3f; %.5f r %.3f); sd masked rows %.3f DN'
          % (f['frame'], out['masked_over_active'], out['raw']['slope_row_mean'], out['raw']['slope_edge'], out['raw']['only_row_mean'], out['raw']['corr_row_mean'],
             out['raw']['only_edge'], out['raw']['corr_edge'], out['highpass']['slope_row_mean'], out['highpass']['slope_edge'], out['highpass']['only_row_mean'],
             out['highpass']['corr_row_mean'], out['highpass']['only_edge'], out['highpass']['corr_edge'], out['raw']['sd_masked']))
json.dump(result, open(a.out, 'w'), indent=1)
