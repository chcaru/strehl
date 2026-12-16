"""Review of the night 6 analysis: the isotropic detail level beside Q, on the furnace's failing input and on night 6.

  python rv_level.py > results/level.txt

A smear along y alone lowers the level by about half its loss of y energy; more than that is an isotropic loss
(defocus, a two-axis shake, the lamp). Lamp (165 W) first lit on night 6 at 02:48:25 (host log), 7.05 min after
the stop; night 5 at 02:46:28; night 4 at 02:41:16, an hour before F-on 2.
"""
import numpy as np

import rv_common as R

F = {t: [f for f in R.frames(t) if f['tier'] == 'base'] for t in ('C7', 'Fon2', 'P1', 'P2', 'P3', 'P4', 'P5')}
k = 1
ref = R.mean_maps(F['C7'])
tl = R.choose(ref, k)
q = [R.q(R.maps(f), ref, tl, k) for f in F['Fon2']]
lv = [R.level(R.maps(f), ref, tl, k) for f in F['Fon2']]
print('Fon2 vs C7: Q median %.4f, level median %.4f; y energy kept %.4f, so a y-only loss would give level %.4f' % (
    np.median(q), np.median(lv), np.median(np.array(q) ** 2 * np.array(lv)), 0.5 * (1 + np.median(q) ** 2)))
lamp0 = 1797331705000  # 02:48:25 local, night 6
stop6 = 1797331282790
for b in ('P1', 'P2', 'P3', 'P4', 'P5'):
    late = [f for c in ('P3', 'P4', 'P5') if c != b for f in F[c]]
    ref = R.mean_maps(late)
    tl = R.choose(ref, k)
    q = np.array([R.q(R.maps(f), ref, tl, k) for f in F[b]])
    lv = np.array([R.level(R.maps(f), ref, tl, k) for f in F[b]])
    t = np.array([(f['t'] - stop6) / 6e4 for f in F[b]])
    tl_ = np.array([(f['t'] - lamp0) / 6e4 for f in F[b]])
    print('%s %4.1f-%4.1f min after the stop, lamp on %4.1f-%4.1f min: Q %.4f level %.4f (first group %.4f, last %.4f);'
          ' level expected from Q alone %.4f' % (b, t.min(), t.max(), tl_.min(), tl_.max(), np.median(q), np.median(lv),
                                                 np.median(lv[:4]), np.median(lv[-4:]), np.median(0.5 * (1 + q ** 2))))
