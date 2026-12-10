"""Root, P4: what an exact assembly could deliver from the four shots as they really sat (DERIVED bound).

  python memberbound.py <out.json> <tag>[:first:count[:label]] ...

Each member samples a colour on a lattice of period 2 photosites. With the members at their nominal places
the four lattices of red (or blue) tile the plane, and the eight of green tile it twice. With a member
displaced, the lattices no longer tile it, but the picture is band-limited below 0.5 cycles/px (the optics
cut off at 0.41 to 0.46), so the four aliases that fold onto one frequency of a period-2 lattice can still be
solved for from the four (or eight) lattices' spectra if their positions are known:

    Y_k(f) = 1/4 * sum over a in {0,1}^2 of X(f + a/2) * exp(2 pi i (f + a/2) . p_k)

The matrix is diag(exp(2 pi i f . p_k)) * B with B[k, a] = exp(pi i a . p_k) / 4, so the noise of the
solution does not depend on the frequency: the variance of alias a is sigma^2 * inv(B^H B)[a, a]. Reported
here: that variance, averaged over the four aliases, over the same for the nominal places (1.00 = a
perfectly placed group). This is the noise an exact (all orders, least squares) assembly would carry with
no aliasing error left, given rigid member displacements known exactly. It is a bound, not a measurement:
the displacements are known to 0.02-0.1 photosite, the motion is taken as rigid, and nothing is said about
blur inside the exposures. For comparison: one member alone has a quarter of the samples (noise 4.00 in
red and blue before any demosaicing error), and a group whose displaced member lands exactly on another's
lattice has three lattices for four aliases (the matrix is singular: infinite here; with a prior it is a
demosaic of that colour's missing parity).

Control: the nominal places must read 1.000 for red, green and blue; a member moved by exactly one photosite
onto another's parity must be singular for red and blue and finite for green.
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ALIAS = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], float)
SITES = {'red': [(0, 0)], 'green': [(0, 1), (1, 0)], 'blue': [(1, 1)]}        # RGGB, (y, x)


def gain(d, colour):
    """d: (4, 2) scene displacement of each member against member 1, photosites (y, x)."""
    pos = np.array([np.array(c, float) - d[k] for k in range(4) for c in SITES[colour]])
    B = np.exp(1j * np.pi * pos @ ALIAS.T) / 4
    M = B.conj().T @ B
    try:
        v = np.real(np.diag(np.linalg.inv(M))).mean()
    except np.linalg.LinAlgError:
        return float('inf')
    if not np.isfinite(v) or np.linalg.cond(M) > 1e9:
        return float('inf')
    return float(v)


def main():
    out = pathlib.Path(sys.argv[1])
    res = {}
    nominal = None
    for sp in sys.argv[2:]:
        parts = sp.split(':')
        d = json.load(open(HERE / ('results-memberstack-%s.json' % parts[0])))
        seq = np.array(d['nominal_sequence'], float)
        if nominal is None:
            nominal = {c: gain(seq, c) for c in SITES}
            slip = seq.copy()
            slip[1] = seq[1] + [-1, 0]                       # member 2 back onto member 1's parity
            print('control: nominal', {c: round(gain(seq, c) / nominal[c], 3) for c in SITES},
                  ' member 2 on member 1 parity:', {c: gain(slip, c) / nominal[c] for c in SITES})
        groups = d['groups']
        if len(parts) >= 3:
            groups = groups[int(parts[1]):int(parts[1]) + int(parts[2])]
        label = parts[3] if len(parts) > 3 else sp
        rows = []
        for g in groups:
            if any(m['median'] is None for m in g['members']):
                continue
            dd = np.vstack([[0, 0], [m['median'] for m in g['members']]])
            rows.append([gain(dd, c) / nominal[c] for c in ('red', 'green', 'blue')])
        r = np.array(rows)
        s = {}
        for j, c in enumerate(('red', 'green', 'blue')):
            v = r[:, j]
            s[c] = {'median': round(float(np.median(v)), 3), 'p75': round(float(np.percentile(v, 75)), 3),
                    'p90': round(float(np.percentile(v, 90)), 3), 'max': round(float(v.max()), 2),
                    'share_over_1.25': round(float((v > 1.25).mean()), 3), 'share_over_2': round(float((v > 2).mean()), 3),
                    'share_over_4': round(float((v > 4).mean()), 3)}
        s['groups'] = len(rows)
        res[label] = s
        print('%-26s n %3d  red median %.2f p75 %.2f p90 %.2f max %.1f (>2: %.2f, >4: %.2f)   green median %.3f p90 %.2f max %.2f   blue median %.2f p90 %.2f' % (
            label, len(rows), s['red']['median'], s['red']['p75'], s['red']['p90'], s['red']['max'], s['red']['share_over_2'], s['red']['share_over_4'],
            s['green']['median'], s['green']['p90'], s['green']['max'], s['blue']['median'], s['blue']['p90']))
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
