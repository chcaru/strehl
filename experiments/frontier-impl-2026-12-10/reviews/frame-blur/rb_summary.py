"""Review of lane frame-blur: tables from members-review.json (rb_analyse.py).

  python rb_summary.py <members-review.json> > summary.txt

Thresholds for this review's measure are set on n1 alone (the still stack), never on n2 to n4: a member is "smeared
(M)" when its Qg is under n1's lowest Qg, and "smeared (Ma)" when its Qa is under n1's lowest Qa.
"""
import collections
import json
import sys

import numpy as np

d = json.load(open(sys.argv[1]))
M = d['members']
print('reproduction:', d['reproduction'])
n1 = [m for m in M if m['tag'] == 'n1']
tg = min(m['Qg'] for m in n1)
ta = min(m['Qa'] for m in n1 if m['Qa'] is not None)
print('thresholds from n1: Qg < %.3f, Qa < %.3f' % (tg, ta))
print('n1 Qg quantiles 1/5/50/95/99: %s' % np.round(np.percentile([m['Qg'] for m in n1], [1, 5, 50, 95, 99]), 3))
print('n1 Qa quantiles 1/5/50/95/99: %s' % np.round(np.percentile([m['Qa'] for m in n1 if m['Qa']], [1, 5, 50, 95, 99]), 3))
print()
print('Agreement per stack (lane rule 2 flag L; review in-group M; review absolute Ma):')
print('%-4s %4s | %5s %5s %5s | %-26s | %-26s | %s' % ('tag', 'n', 'L', 'M', 'Ma', 'L vs M (both/L only/M only)',
                                                    'L vs Ma (both/L/Ma)', 'all three agree'))
for t in ('n1', 'n2', 'n3', 'n4'):
    ms = [m for m in M if m['tag'] == t]
    L = np.array([m['flag'] for m in ms])
    Mm = np.array([m['Qg'] < tg for m in ms])
    Ma = np.array([(m['Qa'] if m['Qa'] is not None else 9) < ta for m in ms])
    agree = np.mean((L == Mm) & (L == Ma))
    print('%-4s %4d | %5d %5d %5d | %3d / %3d / %3d              | %3d / %3d / %3d              | %.2f' % (
        t, len(ms), L.sum(), Mm.sum(), Ma.sum(), (L & Mm).sum(), (L & ~Mm).sum(), (~L & Mm).sum(),
        (L & Ma).sum(), (L & ~Ma).sum(), (~L & Ma).sum(), agree))
sm = [m for m in M if m['tag'] != 'n1']
print('rank correlation (Spearman) over n2-n4, lane s vs Qg: %.2f, lane s vs Qa: %.2f, Qg vs Qa: %.2f' % tuple(
    np.corrcoef(*[np.argsort(np.argsort(v)) for v in pair])[0, 1] for pair in (
        ([m['s'] for m in sm], [m['Qg'] for m in sm]), ([m['s'] for m in sm], [m['Qa'] for m in sm]),
        ([m['Qg'] for m in sm], [m['Qa'] for m in sm]))))
print()
print('By lane score band (n2-n4): median Qg, median Qa, share M, share Ma')
for lo, hi, lab in ((0, 0.85, 'flagged s<0.85'), (0.85, 0.94, 'flagged 0.85-0.94'), (0.94, 2, 'unflagged')):
    ms = [m for m in sm if lo <= m['s'] < hi and (m['flag'] or lab == 'unflagged')]
    if lab == 'unflagged':
        ms = [m for m in sm if not m['flag']]
    print('  %-18s n %3d  Qg %.3f  Qa %.3f  M %.2f  Ma %.2f' % (lab, len(ms), np.median([m['Qg'] for m in ms]),
          np.median([m['Qa'] for m in ms]), np.mean([m['Qg'] < tg for m in ms]), np.mean([m['Qa'] < ta for m in ms])))
ms = [m for m in n1]
print('  %-18s n %3d  Qg %.3f  Qa %.3f' % ('n1 (all)', len(ms), np.median([m['Qg'] for m in ms]),
                                         np.median([m['Qa'] for m in ms])))
print()
print('Member index: lane flags / review M flags / median Qg, per member 1..4')
for t in ('n1', 'n2', 'n3', 'n4'):
    ms = [m for m in M if m['tag'] == t]
    line = []
    for k in (1, 2, 3, 4):
        mk = [m for m in ms if m['member'] == k]
        line.append('%2d/%2d/%.3f' % (sum(m['flag'] for m in mk), sum(m['Qg'] < tg for m in mk),
                                      np.median([m['Qg'] for m in mk])))
    print('  %s  %s' % (t, '   '.join(line)))
print()
print('Each colour plane alone, lane-flagged members of n2-n4 (Qy/Qx per plane): median, share under 0.97')
fl = [m for m in sm if m['flag']]
un = [m for m in sm if not m['flag']]
for i, c in enumerate(['R', 'G1', 'G2', 'B']):
    v = np.array([m['qy'][i] / m['qx'][i] for m in fl])
    u = np.array([m['qy'][i] / m['qx'][i] for m in un])
    w = np.array([m['qy'][i] / m['qx'][i] for m in n1])
    print('  %-2s flagged median %.3f (under 0.97: %.2f) | unflagged %.3f | n1 %.3f (under 0.97: %.2f)' % (
        c, np.median(v), np.mean(v < 0.97), np.median(u), np.median(w), np.mean(w < 0.97)))
corr = np.corrcoef(np.array([[m['qy'][i] / m['qx'][i] for i in range(4)] for m in sm]).T)
print('  correlation of the per-plane values across n2-n4 members (R,G1,G2,B):')
for row in corr:
    print('   ', ' '.join('%.2f' % v for v in row))
print()
print('Focus: Qx (x detail against the other three, median over planes) of lane-flagged members: median %.3f, '
      'IQR %s; unflagged %.3f; n1 %.3f' % (np.median([np.median(m['qx']) for m in fl]),
                                            np.round(np.percentile([np.median(m['qx']) for m in fl], [25, 75]), 3),
                                            np.median([np.median(m['qx']) for m in un]),
                                            np.median([np.median(m['qx']) for m in n1])))
print()
deep = [m for m in sm if m['Qg'] < 0.85]
mid = [m for m in sm if 0.85 <= m['Qg'] < tg]
for lab, ms in (('Qg < 0.85', deep), ('0.85 <= Qg < n1 min', mid)):
    th = np.array([m['theta'] for m in ms])
    print('Direction of the loss, %s (n %d): median %.1f deg, quartiles %s, share within 85-95: %.2f' % (
        lab, len(ms), np.median(th), np.round(np.percentile(th, [25, 75]), 1), np.mean((th > 85) & (th < 95))))
th = np.array([m['theta'] for m in deep])
print('  deep, per stack: ' + ', '.join('%s %.1f (n %d)' % (t, np.median([m['theta'] for m in deep if m['tag'] == t]),
                                                            sum(m['tag'] == t for m in deep)) for t in ('n2', 'n3', 'n4')
                                         if any(m['tag'] == t for m in deep)))
print()
print('Noise on the 16 darkest tiles, raw power high-y over high-x (G1): flagged median %.3f, unflagged %.3f, n1 %.3f'
      % (np.median([m['noise_yx'] for m in fl]), np.median([m['noise_yx'] for m in un]),
         np.median([m['noise_yx'] for m in n1])))
print('Row profile RMS (after a 31-row running median, over the mean), G1: flagged median %.2e, unflagged %.2e, '
      'n1 %.2e; deep (Qg<0.85) %.2e' % (np.median([m['rows_rms'][1] for m in fl]),
                                        np.median([m['rows_rms'][1] for m in un]),
                                        np.median([m['rows_rms'][1] for m in n1]),
                                        np.median([m['rows_rms'][1] for m in deep])))
