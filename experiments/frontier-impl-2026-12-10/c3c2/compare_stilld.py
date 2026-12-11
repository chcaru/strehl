"""Lane c3c2: the Rust stillness series on stillD against the research round's Python.

    python compare_stilld.py <strehl stillness series JSON>

Reads, beside this script's repository: experiments/frontier-2026-12-10/rig/results-furnace.json (the Python
per-group B1/B2 of `furnace_an.py`, single-member lattice unit over 45 tiles) and
results-memberstack-stillD.json (`memberstack.py`: the scene's displacement against member 1, (y, x) photosites,
median over ten windows, phase correlation on 2 x 2 binned frames). Prints:

1. per group the Rust B1/B2 (over the series' mean) against the Python's, and their differences;
2. the furnace figure both ways: furnace-on groups (11-29) over the settled furnace-off groups (3-9), with the
   error the Python used (standard errors over groups, combined);
3. the members' offsets: Rust's engine convention is (x, y) of member k's photosite that sees member 1's
   site, which is minus the scene's displacement; so Python (y, x) = (-y_rust, -x_rust). Per member and axis
   the difference, its rms, the largest and the share within 0.05 photosite.
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
RIG = HERE.parents[1] / 'frontier-2026-12-10' / 'rig'

rust = json.load(open(sys.argv[1]))
py = json.load(open(RIG / 'results-furnace.json'))
ms = json.load(open(RIG / 'results-memberstack-stillD.json'))

R = np.array([g['relative'] for g in rust['groups']])
P = np.array([[r['b1'], r['b2']] for r in py['rows']])
assert len(R) == len(P) == 30, (len(R), len(P))
print('tiles: Rust %d, Python %d' % (rust['tiles'], py['tiles']))
print('per group, Rust - Python: B1 rms %.4f max %.4f | B2 rms %.4f max %.4f' % (
    np.sqrt(((R - P)[:, 0] ** 2).mean()), np.abs(R - P)[:, 0].max(), np.sqrt(((R - P)[:, 1] ** 2).mean()), np.abs(R - P)[:, 1].max()))

on = np.arange(11, 30)
off = np.arange(3, 10)


def ratio(per):
    r = per[on].mean(0) / per[off].mean(0)
    se = r * np.sqrt((per[on].std(0, ddof=1) ** 2 / len(on)) / per[on].mean(0) ** 2
                     + (per[off].std(0, ddof=1) ** 2 / len(off)) / per[off].mean(0) ** 2)
    return r, se


for name, per in (('Rust', R), ('Python', P)):
    r, se = ratio(per)
    print('%-6s furnace on (groups 11-29) over settled off (3-9): B1 %.4f +- %.4f  B2 %.4f +- %.4f' % (name, r[0], se[0], r[1], se[1]))
rr, rse = ratio(R)
pr, pse = ratio(P)
print('difference Rust - Python: B1 %+.4f  B2 %+.4f  (in units of the Python error: %.2f, %.2f)' % (
    rr[0] - pr[0], rr[1] - pr[1], (rr[0] - pr[0]) / pse[0], (rr[1] - pr[1]) / pse[1]))

d = []
for g, m in zip(rust['groups'], ms['groups']):
    pl = g['placement']
    for k in range(3):
        x, y = pl['members'][k + 1]['offset']
        py_y, py_x = m['members'][k]['median']
        sp = m['members'][k]['spread']
        n = m['members'][k]['n']
        d.append([k + 2, -y - py_y, -x - py_x, sp[0] / np.sqrt(n), sp[1] / np.sqrt(n)])
d = np.array(d)
z = d[:, 1:3] / np.maximum(d[:, 3:5], 1e-3)
print('the differences over the Python median\'s own standard error (its windows\' spread / sqrt(n)): '
      'median |z| %.2f, share |z| < 2 %.2f, < 3 %.2f; the Python error itself: median %.3f photosite' % (
          np.median(np.abs(z)), (np.abs(z) < 2).mean(), (np.abs(z) < 3).mean(), np.median(d[:, 3:5])))
d = d[:, :3]
for k in (2, 3, 4):
    e = d[d[:, 0] == k][:, 1:]
    print('member %d: Rust - Python (y, x) rms %.3f %.3f, largest %.3f %.3f photosite' % (
        k, np.sqrt((e[:, 0] ** 2).mean()), np.sqrt((e[:, 1] ** 2).mean()), np.abs(e[:, 0]).max(), np.abs(e[:, 1]).max()))
e = d[:, 1:]
print('all members and axes: rms %.3f, median |d| %.3f, largest %.3f, share within 0.05 %.2f, within 0.10 %.2f (n %d)' % (
    np.sqrt((e ** 2).mean()), np.median(np.abs(e)), np.abs(e).max(), (np.abs(e) <= 0.05).mean(), (np.abs(e) <= 0.10).mean(), e.size))
mean_bias = e.mean(0)
print('mean difference (y, x): %+.3f %+.3f' % tuple(mean_bias))
