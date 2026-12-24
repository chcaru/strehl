"""Rehearses a request to turn the specimen on the relief the survey already gives. From the cells of cells.py only.

    python -B rehearse.py RAWS_DIR OUT_DIR SURVEY FULL TAG [NA]

1. The relief: the focus where each tile of 128 px is sharpest, from the survey's frames and from the long capture's.
   How far the two agree is the error of the relief the request would be planned on.
2. The scale of depth: how fast the disc of a bright glint grows with focus gives depth in picture px a focus unit,
   once the lens's numerical aperture at the subject is known (NA; an assumption here).
3. The rehearsal: the turn about each axis that leaves the least depth over the body, the planes it saves, and the error
   of that answer when it is planned on the survey but the long capture is right. A planted turn must come back.
4. Whether the turn can be read back from the live view: by the outline alone, and by depth.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as nd

import verdict as v

TILE = 128


def relief(raws, name):
    f, s, c = v.load(raws / (name + '.npz'))
    m, _ = v.outline(c[:, 3].max(0))
    at, ok, rng = v.depth(c, f, m)
    return f, c, m, at, ok


def fit(at, ok):
    """Robust plane: focus units a px of picture along rows and columns."""
    y, x = np.nonzero(ok)
    z = at[ok]
    a = np.c_[y * TILE, x * TILE, np.ones(len(y))].astype(float)
    w = np.ones(len(z))
    for _ in range(30):
        p = np.linalg.lstsq(a * w[:, None], z * w, rcond=None)[0]
        r = z - a @ p
        s = 1.4826 * np.median(np.abs(r - np.median(r))) + 1
        w = 1 / np.maximum(1, np.abs(r) / (1.5 * s))
    return p


def span(z):
    return float(np.subtract(*np.percentile(z, (98, 2))))


def glint_growth(f, c, m):
    """px of disc radius a focus unit, from isolated bright glints seen far out of focus."""
    g = c[:, 0]
    out = []
    peak = g.max(0)
    order = np.argsort(peak.ravel())[::-1]
    taken = []
    for i in order[:4000]:
        y, x = divmod(int(i), g.shape[2])
        if y < 14 or x < 14 or y > g.shape[1] - 15 or x > g.shape[2] - 15 or any(abs(y - a) + abs(x - b) < 24 for a, b in taken):
            continue
        taken.append((y, x))
        if len(taken) > 60:
            break
        t = g[:, y, x].argmax()
        rs, ds = [], []
        for k in range(len(f)):
            d = abs(f[k] - f[t])
            if d < 700:
                continue
            w = g[k, y - 14:y + 15, x - 14:x + 15]
            w = w - np.percentile(w, 30)
            top = np.percentile(w, 99)
            lab, _ = nd.label(w > top / 2)
            i0 = lab[12:17, 12:17].max()
            if not i0:
                continue
            area = (lab == i0).sum()
            rs.append(np.sqrt(area / np.pi) * v.CELL)
            ds.append(d)
        if len(rs) >= 4 and np.ptp(ds) > 600:
            p = np.polyfit(ds, rs, 1)
            res = np.std(np.array(rs) - np.polyval(p, ds))
            if p[0] > 0 and res < 12:
                out.append(float(p[0]))
    return out


def main(raws, out, survey, full, tag, na='0.054'):
    raws, out, na = pathlib.Path(raws), pathlib.Path(out), float(na)
    fs, cs, ms, zs, oks = relief(raws, survey)
    ff, cf, mf, zf, okf = relief(raws, full)
    both = oks & okf
    d = zs[both] - zf[both]
    res = {'subject': tag, 'tiles': int(both.sum()), 'relief_error_median_abs': float(np.median(np.abs(d))), 'relief_error_p90': float(np.percentile(np.abs(d), 90)),
           'control_shuffled_median_abs': float(np.median(np.abs(np.random.default_rng(1).permutation(zs[both]) - zf[both])))}
    grow = glint_growth(ff, cf, mf)
    slope = float(np.median(grow)) if grow else None
    res['glint_discs'] = len(grow)
    res['disc_radius_px_a_unit'] = slope
    k = slope / na if slope else None        # depth in picture px a focus unit
    res['depth_px_a_unit'] = k
    # the body only: tiles well inside, so legs and antennae do not steer the turn
    inner = nd.binary_opening(okf | nd.binary_closing(okf, iterations=2), np.ones((5, 5)))
    ps, pf = fit(zs, oks & inner), fit(zf, okf & inner)
    y, x = np.mgrid[:zf.shape[0], :zf.shape[1]] * TILE
    for name, sel in (('body', okf & inner), ('all', okf)):
        z = zf[sel]
        flat_true = z - (pf[0] * y[sel] + pf[1] * x[sel])
        flat_from_survey = z - (ps[0] * y[sel] + ps[1] * x[sel])
        res[name] = {'tiles': int(sel.sum()), 'depth_now': span(z), 'depth_after_best_turn': span(flat_true), 'depth_after_the_surveys_turn': span(flat_from_survey)}
    if k:
        deg = lambda p: [round(float(np.degrees(np.arctan(q * k))), 2) for q in p[:2]]
        res['turn_degrees_long_capture'] = deg(pf)
        res['turn_degrees_survey'] = deg(ps)
        # planted turn: 5 degrees about each axis added to the survey's relief must come back
        for i, ax in enumerate(('along_rows', 'along_columns')):
            add = np.tan(np.radians(5)) / k * (y if i == 0 else x)
            res['planted_5_degrees_' + ax] = [round(a - b, 2) for a, b in zip(deg(fit(zs + add, oks & inner)), deg(ps))]
        # what the outline alone would show of a 5 degree turn: rigid turn of the relief, silhouette before and after
        zz = np.where(okf, zf, np.nan)
        zpx = (zz - np.nanmedian(zz)) * k
        t = np.radians(5)
        for i, ax in enumerate(('along_rows', 'along_columns')):
            u = (y if i == 0 else x)[okf].astype(float)
            c0 = u.mean()
            moved = (u - c0) * np.cos(t) + zpx[okf] * np.sin(t) + c0 - u
            res['outline_and_marks_move_px_at_5_degrees_' + ax] = {'median_abs_after_shift': round(float(np.median(np.abs(moved - np.median(moved)))), 1), 'p95': round(float(np.percentile(np.abs(moved - np.median(moved)), 95)), 1)}
            res['depth_moves_units_at_5_degrees_' + ax] = round(float(np.tan(t) / k * np.ptp(u)), 0)
    print(json.dumps(res, indent=1))
    (out / ('rehearse-%s.json' % survey)).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
