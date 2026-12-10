"""Optics lane: two restoration dumps of the same subject at two apertures, compared (mid focus).

  python dump_pair.py <dump wide.json> <dump stopped.json> <N wide> <N stopped> <green cutoff of the stopped arm>

The butterfly was stacked at f/5.6 and at f/8 from the same mount. Each dump holds, per usable
in-focus tile, the reference frames' signal spectrum (cross-spectrum of the two frames nearest the
tile's focus). Per channel: the pooled reference signal of the wide arm over the stopped arm's by
0.02 ring, on the tiles both dumps use (same origin) if there are at least 10, else on all tiles of
each, against the ratio two diffraction-limited lenses would give, [MTF_diff(f / fc_w) /
MTF_diff(f / fc_s)]^2 with fc_w = fc_s N_s / N_w.

Weak by construction, and stated as such: the reference frame is the nearest PLANE, not the tile's
best focus (a coarser plane step lowers one arm), the two stacks were shot hours apart (framing and
light may differ), the tiles may not be the same, and a specular subject does not fill the two
pupils alike (optics.md 1.9). It can show a large deficit; it cannot measure a small one.
"""
import json
import sys

import numpy as np


def mtf_diff(s):
    s = np.clip(s, 0, 1)
    return (2 / np.pi) * (np.arccos(s) - s * np.sqrt(1 - s * s))


def main():
    A = json.load(open(sys.argv[1]))
    B = json.load(open(sys.argv[2]))
    nw, ns, fcs = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
    c = np.array(A['centres'])
    ta = {(t['x0'], t['y0']): t for t in A['tile_records'] if not t['hot']}
    tb = {(t['x0'], t['y0']): t for t in B['tile_records'] if not t['hot']}
    both = sorted(set(ta) & set(tb))
    print('usable tiles: wide %d, stopped %d, same origin in both %d' % (len(ta), len(tb), len(both)))
    use_a = [ta[k] for k in both] if len(both) >= 10 else list(ta.values())
    use_b = [tb[k] for k in both] if len(both) >= 10 else list(tb.values())
    print('compared on', 'the shared tiles' if len(both) >= 10 else 'all tiles of each (NOT the same tiles)')
    lam = (600.0, 535.0, 465.0)
    print('   f     ' + '   '.join('%s: wide/stopped   diffraction' % n for n in 'RGB'))
    for f0 in np.arange(0.07, 0.48, 0.04):
        m = (c >= f0 - 0.02) & (c < f0 + 0.02)
        row = '  %.2f  ' % f0
        for k in range(3):
            sa = np.mean([np.array(t['channels'][k]['ref_signal'])[m].sum() for t in use_a])
            sb = np.mean([np.array(t['channels'][k]['ref_signal'])[m].sum() for t in use_b])
            fs = fcs * 535.0 / lam[k]
            fw = fs * ns / nw
            d = (mtf_diff(f0 / fw) / max(mtf_diff(f0 / fs), 1e-6)) ** 2
            row += '   %7.2f        %6.2f      ' % (sa / sb if sb > 0 else np.nan, d)
        print(row)
    for name, D in (('wide', A), ('stopped', B)):
        g = D['channels'][1]
        s, n = np.array(g['ref_signal']), np.array(g['ref_noise'])
        print(name, 'green reference S/N at 0.11 / 0.21 / 0.31 / 0.41: ' + ' / '.join('%.1f' % (s[(c >= f - 0.02) & (c < f + 0.02)].sum() / n[(c >= f - 0.02) & (c < f + 0.02)].sum()) for f in (0.11, 0.21, 0.31, 0.41)))


if __name__ == '__main__':
    main()
