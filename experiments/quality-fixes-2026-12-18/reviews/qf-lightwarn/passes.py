"""Review of qf-lightwarn: does a frame's light follow the lens rather than the lamp?

    python -I passes.py <dump dir> <capture key> [<capture key> ...]

Captures that sweep the same focus range at different times. Per capture: the level of each plane from the lane's own
estimator (chain of the joint steps between neighbouring frames of one shutter, in capture order) and from the whole
frame's green sum, both fitted against the lens position (a straight line in log light). Printed: the slope per 1 000
lens units, the change over the whole sweep that the line gives, and the rms of what is left. A lamp that drifts gives
each sweep its own slope; the lens gives every sweep the same one.
"""
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import sums as S  # noqa: E402


def main():
    d = sys.argv[1]
    print('capture                         frames  lens from    to | whole frame: %/1000  over sweep  rest rms | '
          'chain of steps: %/1000  over sweep  rest rms')
    for key in sys.argv[2:]:
        lines, a = S.load(d + '/' + key)
        best = max({v['shutter'] for v in lines}, key=lambda s: sum(v['shutter'] == s for v in lines))
        ix = [i for i, v in enumerate(lines) if v['shutter'] == best and v['member'] == 1 and v['used']]
        t = np.array([lines[i]['target'] for i in ix], float)
        tot, ch, lv = [], [], 0.0
        for k, i in enumerate(ix):
            tot.append(math.log((a[i][:, 1] + a[i][:, 2]).astype(float).sum()))
            if k:
                s = S.step(a[ix[k - 1]], a[i])
                lv += s[0] if s else 0.0
            ch.append(lv)
        out = '%-32s %4d   %6d %6d |' % (key, len(ix), t.min(), t.max())
        for y in (np.array(tot), np.array(ch)):
            p = np.polyfit(t, y, 1)
            out += '  %+7.2f   %+7.1f %%   %5.2f %% |' % (100 * math.expm1(p[0] * 1000),
                                                      100 * math.expm1(p[0] * (t.max() - t.min())),
                                                      100 * (y - np.polyval(p, t)).std())
        print(out)


if __name__ == '__main__':
    main()
