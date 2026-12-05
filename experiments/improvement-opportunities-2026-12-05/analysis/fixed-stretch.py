"""Row-dependent motion at one focus position: single shots against four-shot members.

  python fixed-stretch.py <series.jsonl> <scratch> <out.json> <label> ...

Each label is a capture of many exposures at ONE focus position and one shutter time (rig/extra.py
shutterab: 40 single shots, 10 four-shot groups, 40 single shots, all 1/30 s). Nothing changes
between two exposures but time (and, inside a four-shot group, the sensor's one-photosite step), so
the displacement of the glints between two exposures is the rig's motion. A motion of the whole
picture is one number. A motion during the readout is a displacement that depends on the row.

Per pair of exposures (consecutive single shots; each member of a four-shot group against member 1)
the glints' displacement is fitted with an affine function of position (frame heights, robust):
row_to_y, row_to_x (time, if the readout is row by row), col_to_y, col_to_x (cannot be time: the
control), with errors from the scatter. Summaries are rms over pairs with the error taken out in
quadrature.

Also written: the common displacement of every exposure against the first (the picture's wander)
with times, and its structure function (rms change against the time between two exposures).
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

import raws

spec = importlib.util.spec_from_file_location('gt', pathlib.Path(__file__).with_name('glint-track.py'))
gt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gt)
HALF, YY, XX = gt.HALF, gt.YY, gt.XX

series, scratch, out = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
folders = {}
for line in open(series):
    r = json.loads(line)
    if 'folder' in r:
        folders[r['label']] = pathlib.Path(r['folder'])


def frames_of(src):
    rows = []
    for line in open(src / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        for f in e['data']['response']['files']:
            rows.append({'name': f['name'], 'group': f['group_id'], 'member': f['member_index'], 'members': f['members'],
                         'ordinal': e['data']['ordinal'], 'unix_ms': e['unix_ms']})
    rows.sort(key=lambda r: (r['ordinal'], r['member']))
    return rows


def load(src, name):
    arw = raws.restore(src / (name + '.straw'), scratch)
    d = raws.load(arw)
    arw.unlink()
    return d


def fit(dd, y, x):
    dd = dd - np.median(dd, 0)
    keep = (np.abs(dd) < 1.2).all(1)
    dd, y, x = dd[keep], y[keep], x[keep]
    A = np.stack([np.ones_like(y), y, x], 1)
    wgt = np.ones(len(y))
    for _ in range(6):
        cy_, *_ = np.linalg.lstsq(A * wgt[:, None], dd[:, 0] * wgt, rcond=None)
        cx_, *_ = np.linalg.lstsq(A * wgt[:, None], dd[:, 1] * wgt, rcond=None)
        r = np.stack([dd[:, 0] - A @ cy_, dd[:, 1] - A @ cx_], 1)
        s = 1.4826 * np.median(np.abs(r)) + 1e-4
        wgt = 1 / np.maximum(1, np.abs(r).max(1) / (2.5 * s))
    cov = np.linalg.inv((A * wgt[:, None]).T @ (A * wgt[:, None]))
    sy, sx = 1.4826 * np.median(np.abs(r[:, 0])), 1.4826 * np.median(np.abs(r[:, 1]))
    se = np.sqrt(np.diag(cov))
    return {'n': int(len(y)), 'row_to_y': float(cy_[1]), 'row_to_x': float(cx_[1]), 'col_to_y': float(cy_[2]),
            'col_to_x': float(cx_[2]), 'se_row_y': float(se[1] * sy), 'se_row_x': float(se[1] * sx),
            'se_col_y': float(se[2] * sy), 'se_col_x': float(se[2] * sx)}


def excess(v, e):
    v, e = np.asarray(v), np.asarray(e)
    return round(float(np.sqrt(max(np.mean(v ** 2) - np.mean(e ** 2), 0))), 3)


res = {}
seeds = None
for label in sys.argv[4:]:
    src = folders[label]
    rows = frames_of(src)
    F = len(rows)
    cen, oks = [], []
    for j, r in enumerate(rows):
        d = load(src, r['name'])
        if seeds is None:                                   # one seed list for every label: the same glints
            k = np.array([1, 2, 1], np.float32) / 4
            lum = ndimage.convolve1d(ndimage.convolve1d(d['cfa'], k, axis=0, mode='nearest'), k, axis=1, mode='nearest')
            sm = ndimage.gaussian_filter(lum, 1.0)
            ys, xs = np.nonzero((sm == ndimage.maximum_filter(sm, size=9)) & (sm > 120))
            H, W = lum.shape
            inside = (ys > 40) & (ys < H - 40) & (xs > 40) & (xs < W - 40)
            ys, xs = ys[inside], xs[inside]
            pk = sm[ys, xs]
            pts = np.stack([ys, xs], 1)
            iso = np.ones(len(ys), bool)
            for a, nbr in enumerate(cKDTree(pts).query_ball_point(pts, 12)):
                for b in nbr:
                    if b != a and pk[b] > 0.25 * pk[a]:
                        iso[a] = False
                        break
            seeds = pts[iso][np.argsort(-pk[iso])][:5000]
            iy, ix = seeds[:, 0], seeds[:, 1]
            n = len(seeds)
            letter = np.array([[d['colours'][d['pattern'][y, x]] for x in (0, 1)] for y in (0, 1)])
            col = letter[(iy[:, None, None] + YY[None].astype(int)) % 2, (ix[:, None, None] + XX[None].astype(int)) % 2]
            green, red = col == 'G', col == 'R'
            v = np.stack([d['cfa'][a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy, ix)])
            bg = np.array([np.median(v[a][gt.RING & green[a]]) for a in range(n)], np.float32)
            v = v - bg[:, None, None]
            rr = np.hypot(YY, XX)[None] < 6
            ar = (v * (red & rr)).sum((1, 2)) / np.maximum((red & rr).sum((1, 2)), 1)
            ag = (v * (green & rr)).sum((1, 2)) / np.maximum((green & rr).sum((1, 2)), 1)
            ratio = np.where(ag > 5, ar / np.maximum(ag, 1e-3), np.nan)
            usable = np.isfinite(ratio) & (ratio > 0.08)
            wsites = green | (red & usable[:, None, None])
            print('seeds', n, 'usable', int(usable.sum()), flush=True)
        v = np.stack([d['cfa'][a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy, ix)])
        clip = np.stack([d['clip'][a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy, ix)]).any((1, 2))
        bg = np.array([np.median(v[a][gt.RING & green[a]]) for a in range(n)], np.float32)
        v = v - bg[:, None, None]
        vn = np.where(red, v / np.where(usable, ratio, 1)[:, None, None], v)
        c1, C1, S1, ok1 = gt.adaptive(vn, wsites, np.zeros(n, np.float32), np.zeros(n, np.float32))
        size = 0.5 * (C1[:, 0] + C1[:, 1])
        cen.append(c1.astype(np.float64))
        oks.append(ok1 & ~clip & usable & (size > 0.5) & (size < 10))
        del d
        if j % 10 == 0:
            print(label, 'frame', j, 'of', F, 'glints ok', int(oks[-1].sum()), flush=True)
    cen, oks = np.array(cen), np.array(oks)
    y = (iy - H / 2) / H
    x = (ix - W / 2) / H
    pairs = []
    four = rows[0]['members'] > 1
    for j in range(F):
        if four:
            a = next(i for i, r in enumerate(rows) if r['group'] == rows[j]['group'])
            if a == j:
                continue
        else:
            if j == 0:
                continue
            a = j - 1
        good = oks[a] & oks[j]
        if good.sum() < 100:
            continue
        f = fit((cen[j] - cen[a])[good], y[good], x[good])
        f.update({'a': a, 'b': j, 'seconds': (rows[j]['unix_ms'] - rows[a]['unix_ms']) / 1000})
        pairs.append(f)
    # wander: common displacement against the first exposure
    common = np.full((F, 2), np.nan)
    for j in range(F):
        good = oks[0] & oks[j]
        if good.sum() >= 50:
            common[j] = np.median((cen[j] - cen[0])[good], 0)
    t = np.array([r['unix_ms'] for r in rows], float) / 1000
    t -= t[0]
    summary = {'frames': F, 'four_shot': bool(four), 'pairs': len(pairs),
               'glints_per_pair_median': int(np.median([p['n'] for p in pairs])) if pairs else 0}
    for key, se in (('row_to_y', 'se_row_y'), ('row_to_x', 'se_row_x'), ('col_to_y', 'se_col_y'), ('col_to_x', 'se_col_x')):
        vals = [p[key] for p in pairs]
        errs = [p[se] for p in pairs]
        summary[key] = {'rms': round(float(np.sqrt(np.mean(np.square(vals)))), 3), 'error_rms': round(float(np.sqrt(np.mean(np.square(errs)))), 3),
                        'excess': excess(vals, errs)}
    summary['stretch'] = {'rms': round(float(np.sqrt(np.mean([(p['row_to_y'] - p['col_to_x']) ** 2 for p in pairs]))), 3),
                          'excess': excess([p['row_to_y'] - p['col_to_x'] for p in pairs],
                                           [np.hypot(p['se_row_y'], p['se_col_x']) for p in pairs])}
    res[label] = {'summary': summary, 'pairs': pairs, 'time_s': [round(float(v), 2) for v in t],
                  'member': [r['member'] for r in rows],
                  'wander_y': [round(float(v), 3) for v in common[:, 0]], 'wander_x': [round(float(v), 3) for v in common[:, 1]]}
    print(label, json.dumps(summary), flush=True)
    json.dump(res, open(out, 'w'), indent=1)
