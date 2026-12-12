"""Reviewer of restore-bright: through-focus width of thin structures on the decoded planes (quad grid).

  python -I tfq.py <structures.json> <out.json> <planes tag>:<render tag> [...]

structures.json: as thin.py ({name: {"roi": [y0, y1, x0, x1] in B5's grid, "dir": "v" | "h", "half": W}}).
For each stack (planes tag, e.g. B6; decoded by decode_planes.py) and its render (e.g. B6): the ROI is mapped to the
render by its geometry (rounded, as thin.py) and halved to the quad grid. Each plane is registered to the render's
master (green, binned 2 x 2) by phase correlation over a 320 x 320 quad window about the structure (upsample 10), and
the ROI is cut from the plane at that offset rounded to whole quad px. Per row (dir v) or column (dir h) the Gaussian
plus linear background of thin.fit_profile is fitted with half-width 6 quad px.

Per plane: the median fitted sigma (quad px) and edge (per quad px) over the rows kept on every plane of every stack
within the structure's "near" range of focus positions (default 56220-56300; set where the structure is sharp),
provided at least half of those rows fit on that plane.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from skimage.registration import phase_cross_correlation

sys.path.insert(0, 'C:/strehl-scratch/impl/review-restore/scripts')
from thin import fit_profile, geom, shift_at  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/review-restore')
P = SCR / 'planes'
W = 160


def main(spec_path, out_path, *pairs):
    spec = json.loads(pathlib.Path(spec_path).read_text())
    stacks = [p.split(':') for p in pairs]
    fits = {}
    regs = {}
    for ptag, rtag in stacks:
        m = tifffile.imread(str(SCR / 'out' / rtag / 'master.tiff'), maxworkers=4)[..., 1].astype(np.float32)
        mq = m[:m.shape[0] // 2 * 2, :m.shape[1] // 2 * 2].reshape(m.shape[0] // 2, 2, m.shape[1] // 2, 2).mean((1, 3))
        del m
        g = geom(rtag)
        targets = json.loads((P / ptag / 'targets.json').read_text())
        fits[ptag] = {}
        regs[ptag] = {}
        for name, s in spec.items():
            y0, y1, x0, x1 = s['roi']
            sy, sx = shift_at(g, (y0 + y1) / 2, (x0 + x1) / 2)
            qy0, qy1 = (y0 + int(round(sy))) // 2, (y1 + int(round(sy))) // 2
            qx0, qx1 = (x0 + int(round(sx))) // 2, (x1 + int(round(sx))) // 2
            cy, cx = max((qy0 + qy1) // 2, W), max((qx0 + qx1) // 2, W)
            a = mq[cy - W:cy + W, cx - W:cx + W]
            per = []
            offs = []
            for row in targets:
                pl = np.load(P / ptag / ('%02d.npy' % row['k']), mmap_mode='r')
                b = np.asarray(pl[cy - W:cy + W, cx - W:cx + W], np.float32)
                sh, _, _ = phase_cross_correlation(a - a.mean(), b - b.mean(), upsample_factor=10, normalization=None)
                dy, dx = int(round(-sh[0])), int(round(-sh[1]))
                offs.append([float(-sh[0]), float(-sh[1])])
                win = np.asarray(pl[qy0 + dy:qy1 + dy, qx0 + dx:qx1 + dx], np.float64)
                if s['dir'] == 'h':
                    win = win.T
                per.append((row['target'], [fit_profile(r, 6) for r in win]))
            fits[ptag][name] = per
            regs[ptag][name] = offs
    out = {}
    for name in spec:
        n = min(len(fits[p][name][0][1]) for p, _ in stacks)
        lo, hi = spec[name].get('near', [56220, 56300])
        keep = [i for i in range(n) if all(m[i] for p, _ in stacks for tg, m in fits[p][name] if lo <= tg <= hi)]
        o = dict(rows=n, rows_kept=len(keep), curves={}, offsets={p: regs[p][name] for p, _ in stacks})
        print('== %s rows kept %d of %d' % (name, len(keep), n))
        for p, _ in stacks:
            c = []
            for target, m in fits[p][name]:
                got = [i for i in keep if m[i]]
                ok = len(got) >= max(3, len(keep) // 2)
                c.append(dict(target=target, n=len(got),
                              sigma=float(np.median([m[i]['sigma'] for i in got])) if ok else None,
                              edge=float(np.median([m[i]['edge'] for i in got])) if ok else None,
                              amp=float(np.median([m[i]['amp'] for i in got])) if ok else None))
            o['curves'][p] = c
            print('  %s sigma | %s' % (p, ' '.join('%d:%s' % (q['target'] - 56000, '-' if q['sigma'] is None
                                                              else '%.2f' % q['sigma']) for q in c)))
            print('  %s edge  | %s' % (p, ' '.join('%d:%s' % (q['target'] - 56000, '-' if q['edge'] is None
                                                              else '%.3f' % q['edge']) for q in c)))
            print('  %s offsets first/last %s %s' % (p, regs[p][name][0], regs[p][name][-1]))
        out[name] = o
    pathlib.Path(out_path).write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
