"""Veil lane, part 2: frame-to-frame gain structure from repeated single RAWs of one smooth lit scene.

  python sensor_flat.py <capture folder> <out.json> [--scratch DIR]

The root's flat series: the lens focused far from the subject (a smooth field), lamp on, the same
exposure repeated (alternating with a second exposure). For every pair of frames of one exposure,
per CFA site, on 16 x 16 block means of the site's lattice (blocks whose mean in the pair is under
MIN_DN are left out):

  overall    median of the ratio frame_j / frame_i (lamp and shutter repeatability)
  halves     median ratio over the left half / over the right half - 1; and the same on the 20
             blocks (640 photosites) either side of the middle column (the step itself)
  columns    the ratio's column profile (median over rows), its step at every block boundary: the
             middle's step against the spread of the steps elsewhere (is the middle special?)
  rows       spread of the ratio's row profile (lamp flicker against the electronic readout)
Also: for the long / short exposure pairs, the same halves statistic of long / short (a step that
depends on exposure time or level), and the left/right ratio against level (gain or offset: an
offset step falls as 1/level, a gain step does not).
"""
import argparse
import collections
import itertools
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import common  # noqa: E402

MIN_DN = 60.0
B = 16

ap = argparse.ArgumentParser()
ap.add_argument('folder')
ap.add_argument('out')
ap.add_argument('--scratch', default='C:/strehl-scratch/frontier/veil/tmp-flat')
a = ap.parse_args()


def blocks(lat):
    h, w = lat.shape
    return lat[:h // B * B, :w // B * B].reshape(h // B, B, w // B, B).mean((1, 3))


groups = common.groups(a.folder)
frames = []
for g in groups:
    for name in g['files']:
        cfa, clip, pattern, meta = common.decode(a.folder, name, a.scratch)
        frames.append({'iso': g['iso'], 'shutter': round(g['shutter'], 4), 'at': g['at'],
                       'b': {pattern[sy][sx]: blocks(cfa[sy::2, sx::2]) for sy in (0, 1) for sx in (0, 1)},
                       'max': float(cfa.max())})
classes = collections.defaultdict(list)
for i, f in enumerate(frames):
    classes[(f['iso'], f['shutter'])].append(i)
result = {'frames': [{'iso': f['iso'], 'shutter': f['shutter'], 'at': f['at'], 'max': f['max'],
                      'mean_G1': float(f['b']['G1'].mean())} for f in frames], 'pairs': [], 'cross': []}


def stats(num, den, site):
    n, d = frames[num]['b'][site], frames[den]['b'][site]
    ok = (n > MIN_DN) & (d > MIN_DN)
    r = np.where(ok, n / np.maximum(d, 1e-6), np.nan)
    w = r.shape[1]
    mid = w // 2
    overall = float(np.nanmedian(r))
    left, right = np.nanmedian(r[:, :mid]), np.nanmedian(r[:, mid:])
    sl, sr = np.nanmedian(r[:, mid - 20:mid]), np.nanmedian(r[:, mid:mid + 20])
    col = np.nanmedian(r, axis=0)
    steps = col[1:] - col[:-1]
    row = np.nanmedian(r, axis=1)
    # level dependence of the halves step: thirds of level within 20 blocks of the middle
    lv = 0.5 * (n + d)
    band_l, band_r = np.zeros_like(ok), np.zeros_like(ok)
    band_l[:, mid - 20:mid] = True
    band_r[:, mid:mid + 20] = True
    by_level = []
    okv = lv[ok & (band_l | band_r)]
    if okv.size > 300:
        qs = np.percentile(okv, [0, 33, 67, 100])
        for q0, q1 in zip(qs[:-1], qs[1:]):
            m = ok & (lv >= q0) & (lv <= q1)
            l_, r_ = r[m & band_l], r[m & band_r]
            if l_.size > 30 and r_.size > 30:
                by_level.append((float(0.5 * (q0 + q1)), float(np.median(l_) / np.median(r_) - 1)))
    return {'site': site, 'overall': overall, 'halves': float(left / right - 1), 'step': float(sl / sr - 1),
            'mid_step_profile': float(steps[mid - 1]) if np.isfinite(steps[mid - 1]) else None,
            'other_steps_sd': float(np.nanstd(np.delete(steps, mid - 1))), 'row_sd': float(np.nanstd(row - np.nanmedian(row))),
            'col_sd': float(np.nanstd(col - np.nanmedian(col))), 'blocks': int(ok.sum()), 'by_level': by_level}


for (iso, sh), idx in sorted(classes.items()):
    print('ISO %d %g s: %d frames, mean G1 %s DN, max %s' % (iso, sh, len(idx), [round(frames[i]['b']['G1'].mean(), 1) for i in idx],
                                                            [int(frames[i]['max']) for i in idx]))
    for i, j in itertools.combinations(idx, 2):
        row = {'iso': iso, 'shutter': sh, 'i': i, 'j': j, 'sites': [stats(j, i, s) for s in ('R', 'G1', 'G2', 'B')]}
        result['pairs'].append(row)
        g1 = row['sites'][1]
        if j == i + 2 or (i, j) == (idx[0], idx[-1]):
            print('   pair %2d/%2d: overall %s  halves %s %%  step(640 px) %s %%  mid step %+.5f (others sd %.5f)  row sd %.5f'
                  % (j, i, ' '.join('%.4f' % s['overall'] for s in row['sites']), ' '.join('%+.3f' % (100 * s['halves']) for s in row['sites']),
                     ' '.join('%+.3f' % (100 * s['step']) for s in row['sites']), g1['mid_step_profile'] or 0, g1['other_steps_sd'], g1['row_sd']))
keys = sorted(classes)
for (iso, sh_a), (iso_b, sh_b) in itertools.combinations(keys, 2):
    if iso != iso_b:
        continue
    for i, j in zip(classes[(iso, sh_a)], classes[(iso_b, sh_b)]):
        row = {'iso': iso, 'short': sh_a, 'long': sh_b, 'i': i, 'j': j, 'sites': [stats(j, i, s) for s in ('R', 'G1', 'G2', 'B')]}
        result['cross'].append(row)
        print('   long %g / short %g, frames %d/%d: ratio %s (nominal %.3f)  halves %s %%  step %s %%  by level (G1): %s'
              % (sh_b, sh_a, j, i, ' '.join('%.4f' % s['overall'] for s in row['sites']), sh_b / sh_a,
                 ' '.join('%+.3f' % (100 * s['halves']) for s in row['sites']), ' '.join('%+.3f' % (100 * s['step']) for s in row['sites']),
                 [(round(l), round(100 * v, 3)) for l, v in row['sites'][1]['by_level']]))
json.dump(result, open(a.out, 'w'), indent=1)
