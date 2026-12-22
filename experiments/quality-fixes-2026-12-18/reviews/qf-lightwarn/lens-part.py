"""Review of qf-lightwarn: how much of a warning's change is the lens, not the lamp.

    python -I lens-part.py passes <dump dir>
    python -I lens-part.py windows <dump dir>
    python -I lens-part.py pairs <dump dir> <keyA> <keyB> [...]

passes: for each of day 12's nine sweeps, the warned window's change (the lane's own reading), and the change of the
whole frame's green sum between the same two lens positions in the eight other sweeps (interpolated), median and
range: what the lens does there whatever the lamp did.
windows: the same for the lane's own 16-plane window of each of day 12's 10 aperture runs and 9 sweeps.
pairs: two captures of one subject over one focus range, taken at different times. The level (whole frame, and the
chain of the lane's steps) of each against the lens position; the part both share (their mean) is the lens and the
subject; half their difference is what the lamp did. Printed: the range of each part, and the largest 16-plane change
and neighbour step of the shared part.
"""
import json
import math
import pathlib
import re
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import sums as S  # noqa: E402

SWEEPS = ['stack-1797626167959-115392', 'stack-1797626842362-115392', 'stack-1797627536255-115392',
          'stack-1797643419242-115392', 'stack-1797644122160-115392', 'stack-1797644771725-115392',
          'stack-1797649662650-115392', 'stack-1797650557995-115392', 'stack-1797651230928-115392']
NAMES = ['pass1', 'pass2', 'pass3', 'ap-pass1', 'ap-pass2', 'ap-pass3', 'p4-pass1', 'p4-pass2', 'p4-pass3']


def curve(d, key):
    """(lens position, log whole-frame green, chained lane steps, plane) of the commonest shutter's used member 1."""
    lines, a = S.load(d + '/' + key)
    sh = [v['shutter'] for v in lines if v['tier'] == 'base']
    best = max(set(sh), key=sh.count)
    ix = sorted((i for i, v in enumerate(lines) if v['shutter'] == best and v['member'] == 1 and v['used']),
                key=lambda i: lines[i]['plane'])
    t, w, c, lv = [], [], [], 0.0
    for k, i in enumerate(ix):
        t.append(lines[i]['target'])
        w.append(math.log((a[i][:, 1] + a[i][:, 2]).astype(float).sum()))
        if k:
            s = S.step(a[ix[k - 1]], a[i])
            lv += s[0] if s else 0.0
        c.append(lv)
    return np.array(t, float), np.array(w), np.array(c), [lines[i]['plane'] for i in ix]


def pct(x):
    return 100 * math.expm1(x)


def window(plane, y, n=16):
    """The largest change between two planes at most n apart, and where."""
    best = (0.0, None, None)
    for i in range(len(y)):
        for j in range(i + 1, len(y)):
            if plane[j] - plane[i] > n:
                break
            if abs(y[j] - y[i]) > abs(best[0]):
                best = (y[j] - y[i], plane[i], plane[j])
    return best


def main():
    mode, d = sys.argv[1], sys.argv[2]
    if mode == 'windows':
        summary = {v['key']: v for v in (json.loads(x) for x in open(d + '/summary.jsonl'))}
        ap = sorted(k for k in summary if re.match(r'r[12]-f', k))
        for keys in (ap, SWEEPS):
            cv = {k: curve(d, k) for k in keys}
            for k in keys:
                m = re.search(r'window: Some\(Change \{ from: (\d+), to: (\d+), log: (-?[\d.]+)', summary[k]['reading'])
                a, b, log = int(m.group(1)), int(m.group(2)), float(m.group(3))
                t, w, c, pl = cv[k]
                ta, tb = t[pl.index(a)], t[pl.index(b)]
                oth = []
                for n, (x, y, _, _) in cv.items():
                    o = np.argsort(x, kind='stable')
                    if n != k and x.min() <= min(ta, tb) and x.max() >= max(ta, tb):
                        oth.append(np.interp(tb, x[o], y[o]) - np.interp(ta, x[o], y[o]))
                lens = float(np.median(oth))
                print('%-34s %s planes %3d-%3d, lens %+5d: read %+6.2f %%, whole frame %+6.2f %%, lens part (median '
                      'of %d others) %+5.2f %%, left for the lamp %+6.2f %%' % (
                          k[:34], 'warns ' if abs(math.expm1(abs(log))) >= 0.06 else 'silent', a, b, tb - ta, pct(log),
                          pct(w[pl.index(b)] - w[pl.index(a)]), len(oth), pct(lens),
                          pct(w[pl.index(b)] - w[pl.index(a)] - lens)))
        return
    if mode == 'passes':
        cv = {n: curve(d, k) for n, k in zip(NAMES, SWEEPS)}
        for n, k in zip(NAMES, SWEEPS):
            t, w, c, pl = cv[n]
            summary = [json.loads(x) for x in open(d + '/summary.jsonl')]
            r = next(v for v in summary if v['key'] == k)
            lv, a, b = window(pl, c)
            ta, tb = t[pl.index(a)], t[pl.index(b)]
            others = [pct(np.interp(tb, *o) - np.interp(ta, *o)) for m, (x, y, _, _) in cv.items() if m != n
                      and x.min() <= min(ta, tb) and x.max() >= max(ta, tb)
                      for o in [(x[np.argsort(x, kind='stable')], y[np.argsort(x, kind='stable')])]]
            print('%-9s largest change within 16 planes: %d-%d, lens %d to %d: chain %+.1f %%, whole frame %+.1f %%; '
                  'the other sweeps between those positions: median %+.1f %% (%+.1f to %+.1f) | %s' % (
                      n, a, b, ta, tb, pct(lv), pct(w[pl.index(b)] - w[pl.index(a)]), np.median(others), min(others),
                      max(others), r['words'] or r['summary']))
        return
    for ka, kb in zip(sys.argv[3::2], sys.argv[4::2]):
        a, b = curve(d, ka), curve(d, kb)
        lo, hi = max(a[0].min(), b[0].min()), min(a[0].max(), b[0].max())
        print('\n%s and %s, lens %d to %d' % (ka, kb, lo, hi))
        q = (a[0] >= lo) & (a[0] <= hi)
        o = np.argsort(b[0], kind='stable')
        pl = [p for p, k in zip(a[3], q) if k]
        for name, ya, yb in (('whole frame', a[1], b[1]), ('chain', a[2], b[2])):
            ya = ya[q] - ya[q].mean()
            yb = np.interp(a[0][q], b[0][o], yb[o])
            yb = yb - yb.mean()
            shared, lamp = 0.5 * (ya + yb), 0.5 * (ya - yb)
            w = window(pl, shared)
            st = np.abs(np.diff(shared))
            print('  %-11s range A %.1f %%, B %.1f %%; correlation %.2f; shared part (lens, subject): range %.1f %%, '
                  'largest 16-plane change %.2f %%, largest step %.2f %%; difference: rms %.2f %%' % (
                      name, pct(np.ptp(ya)), pct(np.ptp(yb)), np.corrcoef(ya, yb)[0, 1], pct(np.ptp(shared)),
                      pct(abs(w[0])), pct(st.max()), 100 * 2 * lamp.std()))


if __name__ == '__main__':
    main()
