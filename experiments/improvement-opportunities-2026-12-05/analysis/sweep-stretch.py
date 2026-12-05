"""Meant as the control for rolling-sway.py: is the row-dependent displacement there in single shots too?

RESULT: it does not answer that. The non-similarity terms between consecutive sweep frames depend on
the aperture (each defocused glint slides sideways by its own amount as focus changes), so they
measure the glints' geometry, not the shutter. Kept because that dependence is itself a finding
(section 3.4 of the proposal); fixed-stretch.py and row-trace.py are the control that works.

  python sweep-stretch.py <sweeps folder> <out.json> <label> ...

rolling-sway.py found that between the members of a four-shot highlight group the glints move by an
amount that depends on the row and not on the column, and read it as motion during the electronic
shutter's row-by-row readout. Four-shot members are always taken with the electronic shutter. A
single shot may be taken with the mechanical curtain, which crosses the frame in a few milliseconds.
If the single shots of the focus sweeps (1/30 to 1/8 s, about 1.7 s apart, 6 focus units apart) show
the same row term, they are read out the same way and the reading stands or falls with them; if they
show none, the term belongs to the electronic readout.

Between consecutive frames of a sweep the glints' displacement is fitted with an affine function of
position (frame heights). A focus step is a similarity (scale and roll), so what is reported is what
breaks the similarity: stretch = d(dy)/dy - d(dx)/dx and shear = d(dy)/dx + d(dx)/dy, and the row and
column terms separately (row_to_y = d(dy)/dy has the focus step's scale in it, so it is given after
subtracting d(dx)/dx: that difference is the stretch).
"""
import json
import pathlib
import sys

import numpy as np

root, out = pathlib.Path(sys.argv[1]), sys.argv[2]
H, W = 6336, 9504
res = {}
for label in sys.argv[3:]:
    d = np.load(root / label / 'glints.npz')
    d2 = np.load(root / label / 'glints-rg.npz')
    frame, offs = d['frame'], d['offsets']
    cen, C = d2['cen'].astype(float), d2['C'].astype(float)
    ok = d2['ok'] & np.isfinite(d2['red'])[:, None]
    size = 0.5 * (C[:, :, 0] + C[:, :, 1])
    ok &= (size > 0.5) & (size < 10)
    fidx = frame[:, None] + offs[None, :]
    nf = len(d['focus'])
    pairs = []
    for a in range(nf - 1):
        ta, oa = np.nonzero((fidx == a) & ok)
        tb, ob = np.nonzero((fidx == a + 1) & ok)
        common, ia, ib = np.intersect1d(ta, tb, return_indices=True)
        if len(common) < 150:
            continue
        pa, pb = cen[ta[ia], oa[ia]], cen[tb[ib], ob[ib]]
        dd = pb - pa
        dd = dd - np.median(dd, 0)
        keep = (np.abs(dd) < 1.5).all(1)
        dd, pa = dd[keep], pa[keep]
        y, x = (pa[:, 0] - H / 2) / H, (pa[:, 1] - W / 2) / H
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
        pairs.append({'frame': a, 'glints': int(len(y)),
                      'stretch': float(cy_[1] - cx_[2]), 'stretch_se': float(np.hypot(se[1] * sy, se[2] * sx)),
                      'shear': float(cy_[2] + cx_[1]), 'shear_se': float(np.hypot(se[2] * sy, se[1] * sx)),
                      'scale': float(0.5 * (cy_[1] + cx_[2])), 'roll': float(0.5 * (cy_[2] - cx_[1])),
                      'row_to_x': float(cx_[1]), 'col_to_y': float(cy_[2])})
    st = np.array([p['stretch'] for p in pairs])
    se = np.array([p['stretch_se'] for p in pairs])
    sh = np.array([p['shear'] for p in pairs])
    she = np.array([p['shear_se'] for p in pairs])
    rms = lambda v: float(np.sqrt(np.mean(np.square(v))))
    res[label] = {'pairs': len(pairs), 'glints_median': int(np.median([p['glints'] for p in pairs])) if pairs else 0,
                  'stretch_rms_px_per_frame_height': round(rms(st), 3), 'stretch_error_rms': round(rms(se), 3),
                  'stretch_excess': round(float(np.sqrt(max(np.mean(st ** 2) - np.mean(se ** 2), 0))), 3),
                  'shear_rms': round(rms(sh), 3), 'shear_error_rms': round(rms(she), 3),
                  'shear_excess': round(float(np.sqrt(max(np.mean(sh ** 2) - np.mean(she ** 2), 0))), 3),
                  'row_to_x_rms': round(rms([p['row_to_x'] for p in pairs]), 3),
                  'col_to_y_rms': round(rms([p['col_to_y'] for p in pairs]), 3),
                  'scale_median': round(float(np.median([p['scale'] for p in pairs])), 4),
                  'stretch_series': [round(float(v), 3) for v in st]}
    print(label, json.dumps({k: v for k, v in res[label].items() if k != 'stretch_series'}))
    print('   stretch', res[label]['stretch_series'])
json.dump(res, open(out, 'w'), indent=1)
