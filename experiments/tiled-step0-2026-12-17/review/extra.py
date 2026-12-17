"""Review of lane step0-analysis: quantities derived from the review's own readings (no new pixels read).

1. Light from the noise, not the level: one half's noise power per pixel (contrast units) at the same PIXEL frequency
   (0.30 to 0.45 cycles/px) in the close-up and in the 1x picture. Shot-noise limited, the photons per pixel go as its
   inverse; times m^2 gives light per area of subject. This is what the S/N actually saw (it includes the fold's
   averaging), where the lane's 2.93 is from the mean level alone.
2. Contrast transfer ratio by subject frequency: sqrt of the close-up's signal power over the 1x picture's, each per
   unit of subject frequency (restoration off). 1.0 means the 1x picture carries the same contrast there.
3. The equal-light reading from this review's S/N curves, at the level-based and at the noise-based light ratio.

    python -I extra.py <out.txt>
"""
import json
import pathlib
import sys

import numpy as np

here = pathlib.Path(__file__).parent / 'results'
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import review_detail as R  # noqa: E402

out = []


def say(s):
    out.append(s)
    print(s, flush=True)


def wsum(T):
    h = np.hanning(T)
    return float((h ** 2).sum()) ** 2


CAL = {}
for job, key in (('fail-F1-enlarged', 'model/mean/T10'), ('main-F1-lanepairs', 'model/mean/T10'),
                 ('main-F2-lanepairs', 'model/mean/T10'), ('main-F1-ownpairs', 'model/mean/T10'),
                 ('main-F2-ownpairs', 'model/mean/T10')):
    p = here / (job + '.json')
    if not p.exists():
        say('%s: missing' % job)
        continue
    r = json.loads(p.read_text())
    m, T, Tw = r['m'], r['tile_close'], r['tile_wide']
    rd = r['readings'][key]
    Sc, Sw = np.array(rd['S_close']) / wsum(T), np.array(rd['S_wide']) / wsum(Tw)
    Nc, Nw = np.array(rd['N_close']) / wsum(T), np.array(rd['N_wide']) / wsum(Tw)
    mid = R.MID
    # 1. noise per pixel at the same pixel frequency
    bc = (mid >= 0.30) & (mid <= 0.45)
    bw = (mid * m >= 0.30) & (mid * m <= 0.45)
    ratio_px = float(np.mean(Nw[bw]) / np.mean(Nc[bc]))
    say('%s (%s), m %.4f, %d pairs' % (job, key, m, len(r['pairs'])))
    say('  noise power per px at 0.30 to 0.45 cycles/own px, 1x over close-up: %.3f -> light per area of subject, '
        'close-up over 1x: %.2f (the level says %.3f per px -> %.2f)' % (
            ratio_px, ratio_px * m * m, r['level_close_over_wide_median'], r['level_close_over_wide_median'] * m * m))
    # 2. contrast transfer ratio: per unit subject frequency the close-up's PSD is m^2 times the 1x's for equal
    # transfer (the same contrast spread over m^2 less frequency area)
    tr = np.sqrt(np.maximum(Sc, 0) / np.maximum(Sw * m * m, 1e-30))
    rows = []
    for f in (0.02, 0.047, 0.07, 0.094, 0.12, 0.146, 0.17):
        j = int(np.argmin(np.abs(mid - f)))
        if mid[j] < 0.5 / m:
            rows.append('%.3f: %.2f' % (mid[j], tr[j]))
    say('  contrast transfer close-up / 1x at subject frequency (cycles/close px): ' + ', '.join(rows))
    # the same pairs and geometry with the 1x picture enlarged in place of the close-up (truth: equal content) is the
    # calibration of this transfer (rotated windows over a non-stationary subject do not read 1.0 on their own)
    if job == 'fail-F1-enlarged':
        CAL['F1'] = tr
    cal = CAL.get('F1')
    if cal is not None and job != 'fail-F1-enlarged':
        rel = tr / cal
        say('  the same, over the enlarged-1x calibration: ' + ', '.join(
            '%.3f: %.2f' % (mid[j], rel[j]) for j in [int(np.argmin(np.abs(mid - f))) for f in
                                                       (0.015, 0.025, 0.047, 0.07, 0.094, 0.12, 0.146)]))
        low = float(np.mean(rel[(mid > 0.01) & (mid < 0.03)]))
    else:
        low = None
    # 3. equal light from this review's S/N; and, as a bound, the close-up's S/N also divided by its excess contrast
    # power at the lowest subject frequencies (0.01 to 0.03), which optics cannot explain (lighting, glints, fold)
    snr = np.array(rd['snr_close'])
    for lab, k in (('level', r['level_close_over_wide_median'] * m * m), ('noise', ratio_px * m * m)):
        f, why = R.crossing(snr / k, 0.5, 10.0)
        say('  at equal light (%s-based, S/N / %.2f): f close %.4f (%s), ratio %.3f' % (lab, k, f, why,
                                                                                        f / rd['f_wide']))
        if low is not None:
            f2, why2 = R.crossing(snr / (k * low * low), 0.5, 10.0)
            say('    and over the low-frequency contrast excess (x%.2f in amplitude): ratio %.3f' % (
                low, f2 / rd['f_wide']))
    if low is not None:
        f3, _ = R.crossing(snr / (low * low), 0.5, 10.0)
        say('  as shot, over the low-frequency contrast excess only: ratio %.3f' % (f3 / rd['f_wide']))
pathlib.Path(sys.argv[1]).write_text('\n'.join(out) + '\n', encoding='utf-8')
