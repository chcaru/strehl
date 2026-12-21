"""qf-review-lampsteps, question a: the gate's line on the placebo arms, by the review's own rule (qf-review-depthwin
vsrule.py, 36f91b236, as the lane's vsrule-lampsteps.py copies it: same edge rule, same lift, same rows).

    python -I gate.py <out.txt> [arm=<name>|<work dir> ...] [judges=<name>|<P41to46 dir>|<P47to52 dir> ...]

Lift(d) = median over rows 4100..4250 of (arm - judge) / the judge's level at [edge - 150, edge - 100], at d px
inside the far edge (P10to20 rule). Each arm is read against each judge set; a judge set is the mean of its two
halves. All renders of night 11 share the grid of today's (the placebo renders use the lane's maps re-keyed), the
halves at the review's shifts (+27, -8) and (+18, -6). Also the bright side, arm / today over [edge + 4,
edge + 40]: median and minimum.
Failing input: the arm `today x 0.78` (a uniform level change, no change of light relations) against judges scaled
the same way reads today's lift exactly; against unscaled judges it reads a large negative lift: the judges must be
matched to the arm's level.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
Y0, Y1, X0, X1 = 3900, 4450, 0, 1200
R = 'C:/strehl-scratch/impl/qf-review-depthwin/work/'
Q = 'C:/strehl-scratch/impl/qf-lampsteps/work/'
DS = (-8, -16, -24, -32, -48, -64, -96, -128)


def read(p, dx=0, dy=0):
    m = tifffile.memmap(p + '/master.tiff', mode='r')
    return np.asarray(m[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx, :3], dtype=np.float32).astype(np.float64) @ LUMA


def main():
    out = open(sys.argv[1], 'w')

    def say(s):
        print(s, flush=True)
        out.write(s + '\n')

    arms = {'today': read(R + 'Coff'), 'lane evenly lit': read(Q + 'n11-eq')}
    judges = {'today (review)': (read(R + 'P41to46', 27, -8), read(R + 'P47to52', 18, -6)),
              'lane evenly lit': (read(Q + 'n11-eq-P41to46', 27, -8), read(Q + 'n11-eq-P47to52', 18, -6))}
    for a in sys.argv[2:]:
        k, v = a.split('=', 1)
        if k == 'arm':
            name, p = v.split('|')
            arms[name] = read(p)
        else:
            name, p1, p2 = v.split('|')
            judges[name] = (read(p1, 27, -8), read(p2, 18, -6))
    arms['plant: today x 0.78'] = arms['today'] * 0.78
    judges['plant: today (review) x 0.78'] = tuple(j * 0.78 for j in judges['today (review)'])
    p10 = read(R + 'P10to20', 55, -13)
    allrows = np.arange(4060, 4321) - Y0
    rows = np.arange(4100, 4250) - Y0
    f = ndi.uniform_filter1d(p10, 5, axis=1)
    e = []
    for r in allrows:
        mid = 0.5 * (f[r, 660:700].mean() + np.percentile(f[r, 760:860], 60))
        hit = np.nonzero(f[r, 700:841] > mid)[0]
        e.append(700 + int(hit[0]) if hit.size else 840)
    edge = ndi.median_filter(np.array(e), 9, mode='nearest')[rows - allrows[0]]
    say('far edge (P10to20 rule) rows 4100..4250: median %d' % int(np.median(edge)))
    t = arms['today']
    say('\nbright side, arm / today over [edge + 4, edge + 40]: median, min')
    for k, a in arms.items():
        v = np.array([a[r, c + 4:c + 41].mean() / t[r, c + 4:c + 41].mean() for r, c in zip(rows, edge)])
        say('  %-28s %.3f %.3f' % (k, np.median(v), v.min()))
    say('\nlift at d = %s px, share of the judge level 100..150 px in (judge = mean of its two halves)'
        % ','.join(map(str, DS)))
    for jn, (j1, j2) in judges.items():
        j = 0.5 * (j1 + j2)
        say('judge %s' % jn)
        for k, a in arms.items():
            v = []
            for r, c in zip(rows, edge):
                base = j[r, c - 150:c - 100].mean()
                v.append([(a[r, c + d] - j[r, c + d]) / base for d in DS])
            say('  %-28s %s' % (k, ' '.join('%+.3f' % x for x in np.median(np.array(v), 0))))
    say('\nlevel 100..150 px in (median over rows), each arm and judge, over today\'s')
    for k, a in list(arms.items()) + [('judge ' + n, 0.5 * (x + y)) for n, (x, y) in judges.items()]:
        v = np.median([a[r, c - 150:c - 100].mean() / t[r, c - 150:c - 100].mean() for r, c in zip(rows, edge)])
        say('  %-36s %.4f' % (k, v))
    out.close()


if __name__ == '__main__':
    main()
