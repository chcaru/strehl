"""qf-closeupp0: two sets of placements of the same planes, compared where the merge uses them.

    python -I compare.py <A frames.csv>[:ord] <B frames.csv>[:ord] <out txt> [bands=6] [label=...]

Each table is placement.py's (or a planted truth in the same columns); ':ord' reads the ordinary map's columns.
Planes are matched by focus. Lengths are half-resolution plane px (two native px), rms over a 9 x 9 grid of the plane.
Gauge: both sets are re-expressed from the matched plane nearest the middle of the common range, which is the identity
in both. Reported by band of focus:
  placed    rms of A - B per frame in that gauge: a slow bend shows here and does no harm to the merge
  step      rms of the change of A - B from one matched plane to the next: what blurs or doubles an edge
  near      the same over planes about 140 lens units apart, the span over which one spot stays usable at 2.8x
  scale     A's scale less B's, parts per million, at the band's middle
Also the whole scale range of each, and the plane that is worst.
"""
import pathlib
import sys

import numpy as np

PW, PH = 4752, 3168
P = np.array([x + 1j * y for x in np.linspace(-PW / 2, PW / 2, 9) for y in np.linspace(-PH / 2, PH / 2, 9)])


def load(spec):
    path, ordinary = (spec[:-4], True) if spec.endswith(':ord') else (spec, False)
    t = np.genfromtxt(path, delimiter=',', names=True)
    p = 'ord_' if ordinary else ''
    return t['focus'], (1 + t[p + 'g']) + 1j * t[p + 'rot'], t[p + 'tx'] + 1j * t[p + 'ty']


def main(a, b, out, *opts):
    o = dict(x.split('=', 1) for x in opts)
    fa, Aa, Ta = load(a)
    fb, Ab, Tb = load(b)
    f = np.array(sorted(set(fa) & set(fb)))
    ia, ib = [list(fa).index(x) for x in f], [list(fb).index(x) for x in f]
    Aa, Ta, Ab, Tb = Aa[ia], Ta[ia], Ab[ib], Tb[ib]
    r = int(np.argmin(np.abs(f - 0.5 * (f[0] + f[-1]))))

    def regauge(A, T):                      # reference -> k, as r -> k
        A2 = A / A[r]
        return A2, T - A2 * T[r]
    Aa, Ta = regauge(Aa, Ta)
    Ab, Tb = regauge(Ab, Tb)
    D = (Aa - Ab)[:, None] * P[None] + (Ta - Tb)[:, None]
    rms = np.sqrt((np.abs(D) ** 2).mean(1))
    step = np.sqrt((np.abs(np.diff(D, axis=0)) ** 2).mean(1))
    gap = np.median(np.diff(f))
    n = max(1, int(round(140 / gap)))
    near = np.sqrt((np.abs(D[n:] - D[:-n]) ** 2).mean(1))
    L = ['%s' % o.get('label', a + ' against ' + b),
         '%d common planes, focus %.0f to %.0f, gauge at %.0f; whole scale range A %.3f %%, B %.3f %%'
         % (len(f), f[0], f[-1], f[r], 100 * (abs(Aa[-1] / Aa[0]) - 1), 100 * (abs(Ab[-1] / Ab[0]) - 1)),
         'band            placed rms (max)     step rms (max)     near rms (max), %d planes    scale A - B, ppm' % n]
    edge = np.linspace(f[0], f[-1], int(o.get('bands', 6)) + 1)
    for lo, hi in zip(edge[:-1], edge[1:]):
        q = (f >= lo) & (f <= hi)
        m = (f + gap / 2)[:-1]
        q1 = (m >= lo) & (m <= hi)
        m = 0.5 * (f[n:] + f[:-n])
        q2 = (m >= lo) & (m <= hi)

        def s(v, w):
            return '%.2f (%.2f)' % (np.sqrt((v[w] ** 2).mean()), v[w].max()) if w.any() else '-'
        mid = np.nonzero(q)[0][q.sum() // 2]
        L.append('%.0f-%.0f   %-18s %-18s %-26s %+.0f' % (lo, hi, s(rms, q), s(step, q1), s(near, q2), 1e6 * (Aa[mid].real - Ab[mid].real)))
    L.append('whole: placed %.2f (max %.2f at %.0f), step %.3f (max %.2f at %.0f), near %.3f (max %.2f)' % (
        np.sqrt((rms ** 2).mean()), rms.max(), f[rms.argmax()], np.sqrt((step ** 2).mean()), step.max(), f[step.argmax()],
        np.sqrt((near ** 2).mean()), near.max()))
    print('\n'.join(L))
    with open(out, 'a', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(L) + '\n\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
