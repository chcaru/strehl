"""Is there motion inside one short exposure's readout? Glints across the members of a highlight group.

  python rolling-sway.py <capture folder> <index.json> <glints.npz> <glints-rg.npz> <cache meta.json> <scratch> <out.json> <frame index> ...

Pixel-shift members are taken with the electronic shutter, which reads the rows one after another.
In a 1/30 s member every row is therefore a sample of where the specimen was at that row's moment.
Between two members of a group the glints move by the sensor's one-photosite step plus whatever the
specimen did. A rigid offset is the same for every glint. Motion during the readout is not: it shows
as a displacement that changes down the rows and not across the columns. An affine fit separates the
two: a lens or mount effect (scale, roll) is a similarity (dy/dy = dx/dx, dy/dx = -dx/dy); what
breaks the similarity (stretch = dy/dy - dx/dx, shear = dy/dx + dx/dy) and the curvature left along
the rows is time.

Per group and member (against member 1): the common step, stretch and shear in px over the frame
height with errors from the scatter, and the rms of row-bin medians after the affine against the
same for column bins (the control: time cannot depend on the column). Each group's glint centroids per
member are kept beside the JSON (<out>-NNN.npz) for the pooled fits of rolling-sway-pool.py.
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np
from scipy.spatial import cKDTree

import raws

spec = importlib.util.spec_from_file_location('gt', pathlib.Path(__file__).with_name('glint-track.py'))
gt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gt)
HALF, YY, XX = gt.HALF, gt.YY, gt.XX

src = pathlib.Path(sys.argv[1])
rows = json.loads(pathlib.Path(sys.argv[2]).read_text())
d, d2 = np.load(sys.argv[3]), np.load(sys.argv[4])
meta = json.loads(pathlib.Path(sys.argv[5]).read_text())
scratch, out = pathlib.Path(sys.argv[6]), sys.argv[7]
wanted = [int(a) for a in sys.argv[8:]]
frame, offs = d['frame'], d['offsets']
cen, C, ok, red = d2['cen'].astype(np.float64), d2['C'], d2['ok'], d2['red']
size = 0.5 * (C[:, :, 0] + C[:, :, 1])
by_name = {r['name']: r for r in rows}
H, W = meta['shape']
results = []
if pathlib.Path(out).exists():
    results = json.load(open(out))
done = {r['frame'] for r in results}
for fi in wanted:
    if fi in done:
        continue
    name = meta['frames'][fi]['name']
    group = by_name[name]['group']
    members = sorted((r for r in rows if r['group'] == group), key=lambda r: r['member'])
    t, o = np.nonzero((frame[:, None] + offs[None, :] == fi) & ok & np.isfinite(red)[:, None] & (size > 0.8) & (size < 12))
    p = cen[t, o]
    # one seed per glint
    order = np.argsort(size[t, o])
    taken = np.zeros(len(p), bool)
    keep = []
    tree = cKDTree(p)
    for a in order:
        if taken[a]:
            continue
        keep.append(a)
        taken[tree.query_ball_point(p[a], 4.0)] = True
    keep = np.array(keep)
    p, r = p[keep], red[t[keep]]
    iy, ix = np.round(p[:, 0]).astype(int), np.round(p[:, 1]).astype(int)
    inside = (iy > HALF + 2) & (iy < H - HALF - 2) & (ix > HALF + 2) & (ix < W - HALF - 2)
    p, r, iy, ix = p[inside], r[inside], iy[inside], ix[inside]
    n = len(p)
    cents, oks = [], []
    for m in members:
        arw = raws.restore(src / (m['name'] + '.straw'), scratch)
        raw = raws.load(arw)
        arw.unlink()
        letter = np.array([[raw['colours'][raw['pattern'][y, x]] for x in (0, 1)] for y in (0, 1)])
        v = np.stack([raw['cfa'][a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy, ix)])
        col = letter[(iy[:, None, None] + YY[None].astype(int)) % 2, (ix[:, None, None] + XX[None].astype(int)) % 2]
        g, rd = col == 'G', col == 'R'
        bg = np.array([np.median(v[a][gt.RING & g[a]]) for a in range(n)], np.float32)
        v = v - bg[:, None, None]
        vn = np.where(rd, v / r[:, None, None], v)
        c1, C1, S1, ok1 = gt.adaptive(vn, g | rd, np.zeros(n, np.float32), np.zeros(n, np.float32))
        cents.append(c1.astype(np.float64) + np.stack([iy, ix], 1))
        oks.append(ok1)
        del raw
    y = (p[:, 0] - H / 2) / H          # in frame heights
    x = (p[:, 1] - W / 2) / H
    rec = {'frame': fi, 'focus': meta['frames'][fi]['focus'], 'group': group, 'glints': int(n), 'members': []}
    for mi in range(1, len(members)):
        good = oks[0] & oks[mi]
        dd = (cents[mi] - cents[0])[good]
        yy, xx = y[good], x[good]
        step = np.median(dd, 0)
        dd = dd - step
        keep2 = (np.abs(dd) < 1.0).all(1)
        dd, yy, xx = dd[keep2], yy[keep2], xx[keep2]
        A = np.stack([np.ones_like(yy), yy, xx], 1)
        wgt = np.ones(len(yy))
        for _ in range(6):
            cy_, *_ = np.linalg.lstsq(A * wgt[:, None], dd[:, 0] * wgt, rcond=None)
            cx_, *_ = np.linalg.lstsq(A * wgt[:, None], dd[:, 1] * wgt, rcond=None)
            res = np.stack([dd[:, 0] - A @ cy_, dd[:, 1] - A @ cx_], 1)
            s = 1.4826 * np.median(np.abs(res)) + 1e-4
            wgt = 1 / np.maximum(1, np.abs(res).max(1) / (2.5 * s))
        cov = np.linalg.inv((A * wgt[:, None]).T @ (A * wgt[:, None]))
        sy, sx = 1.4826 * np.median(np.abs(res[:, 0])), 1.4826 * np.median(np.abs(res[:, 1]))
        se_y, se_x = np.sqrt(np.diag(cov)) * sy, np.sqrt(np.diag(cov)) * sx

        def bins(coord, v):
            edges = np.quantile(coord, np.linspace(0, 1, 9))
            meds, ses = [], []
            for a, b in zip(edges[:-1], edges[1:]):
                m = (coord >= a) & (coord <= b)
                meds.append(float(np.median(v[m])))
                ses.append(float(1.2533 * 1.4826 * np.median(np.abs(v[m] - np.median(v[m]))) / np.sqrt(max(m.sum(), 1))))
            return meds, ses
        by_row_y, se_row_y = bins(yy, res[:, 0])
        by_row_x, se_row_x = bins(yy, res[:, 1])
        by_col_y, _ = bins(xx, res[:, 0])
        by_col_x, _ = bins(xx, res[:, 1])
        rec['members'].append({
            'member': members[mi]['member'], 'pairs': int(len(yy)), 'step_px': [round(float(v), 3) for v in step],
            'scatter_px': [round(float(sy), 3), round(float(sx), 3)],
            'stretch_px_per_frame_height': round(float(cy_[1] - cx_[2]), 4), 'stretch_se': round(float(np.hypot(se_y[1], se_x[2])), 4),
            'shear_px_per_frame_height': round(float(cy_[2] + cx_[1]), 4), 'shear_se': round(float(np.hypot(se_y[2], se_x[1])), 4),
            'scale_px_per_frame_height': round(float(0.5 * (cy_[1] + cx_[2])), 4),
            'roll_px_per_frame_height': round(float(0.5 * (cy_[2] - cx_[1])), 4),
            'row_bins_y': [round(v, 3) for v in by_row_y], 'row_bins_x': [round(v, 3) for v in by_row_x],
            'row_bin_se': [round(float(np.median(se_row_y)), 3), round(float(np.median(se_row_x)), 3)],
            'row_bins_rms': [round(float(np.std(by_row_y)), 4), round(float(np.std(by_row_x)), 4)],
            'column_bins_rms_control': [round(float(np.std(by_col_y)), 4), round(float(np.std(by_col_x)), 4)]})
    rec['member_unix_ms'] = [m['unix_ms'] for m in members]
    rec['member_fetch_seconds'] = [m.get('fetch_seconds') for m in members]
    np.savez_compressed(str(out).replace('.json', '-%03d.npz' % fi), y=p[:, 0], x=p[:, 1],
                        cen=np.array(cents), ok=np.array(oks))
    results.append(rec)
    print(json.dumps(rec), flush=True)
    json.dump(results, open(out, 'w'), indent=1)
