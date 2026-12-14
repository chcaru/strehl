"""Lane restore-short: is the loss of confident depth cells at a coarser step only missing travel past the surfaces?

  python -I travel.py <whole out dir> <whole manifest.json> <thinned out dir> <thinned manifest.json>

Each out dir holds a render's result.depth.tif (page 0: focus in fractional frames; page 1: the finest band's peak
contrast, 0 where filled) and result.depth.json. Frames are mapped to lens units by each manifest's focus_positions.

The focus-peak test (`axial-colour.rs` `peak`) reads a surface only with at least 2 frames before it and 2 after it
(kstar >= 2 and kstar <= n - 3). So in the thinned stack a surface "has the travel" when its focus (from the whole
stack, in lens units) lies between the thinned stack's third plane and its third-from-last plane. Over the cells that
are confident in the whole (contrast >= 5, the restoration planner's test), this counts how many are still confident
in the thinned stack: those with the travel and those without. If the thinned stack keeps (nearly) all cells that have
the travel, the loss is travel; if it also loses cells that have it, the frame-counting test refuses them too.
Cells are compared on the same grid (the renders share the capture's frame; the alignment reference may differ by a
fraction of a 16 px cell).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile


def load(d, manifest):
    d = pathlib.Path(d)
    with tifffile.TiffFile(str(d / 'result.depth.tif')) as t:
        focus, contrast = (p.asarray().astype(np.float64) for p in t.pages[:2])
    tg = np.array(json.loads(pathlib.Path(manifest).read_text(encoding='utf-8'))['focus_positions'], float)
    units = np.interp(focus, np.arange(len(tg)), tg)
    return units, contrast, tg


def main(wd, wm, td, tm):
    wu, wc, wt = load(wd, wm)
    tu, tc, tt = load(td, tm)
    n = len(tt)
    lo, hi = tt[2], tt[n - 3]
    conf_w = wc >= 5
    travel = conf_w & (wu >= lo) & (wu <= hi)
    edge = conf_w & ~travel
    conf_t = tc >= 5
    peak_t = tc > 0
    step_w = float(np.median(np.diff(wt)))
    step_t = float(np.median(np.diff(tt)))
    print('whole: %d planes, step %.0f; thinned: %d planes, step %.0f; travel band %.0f..%.0f' % (
        len(wt), step_w, n, step_t, lo, hi))
    for name, m in (('with the travel', travel), ('without it', edge)):
        k = int(m.sum())
        if k == 0:
            print('  %s: 0 cells' % name)
            continue
        agree = np.abs(tu[m & conf_t] - wu[m & conf_t])
        print('  confident in the whole, %s: %d cells; confident in the thinned %.1f %%, with a peak %.1f %%; '
              'median contrast whole %.2f, thinned %.2f; focus agreement (confident both) median %.1f units' % (
                  name, k, 100.0 * (m & conf_t).sum() / k, 100.0 * (m & peak_t).sum() / k,
                  float(np.median(wc[m])), float(np.median(tc[m])),
                  float(np.median(agree)) if agree.size else float('nan')))


if __name__ == '__main__':
    main(*sys.argv[1:5])
