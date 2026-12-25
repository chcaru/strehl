"""The pass lines of the brief, made countable, and the places of hair, both written before any cured picture existed.

    python lines.py ARM [SUBJECT ...]      dev/SUBJECT-ARM.tiff against dev/SUBJECT-today.tiff ; tables/lines-ARM.txt

"today" is the key's port, applied to the master and developed on the same path as the cures, so that a cure differs by its rule alone; it is
held against the program's own picture first (control.txt).

ground   px farther than 15 px from the outline as drawn (true gaps count as ground): exactly 0 today and not with the cure: none
animal   of the lit animal under 0.05 % lost, and in no 64 px square inside the outline more than 40 px
hem      rings 0 to 5, 5 to 20, 20 to 60 px outside the outline as drawn: the mean code (all channels, of 255) not over today's by more than
         0.2, and not one non-black px more
hairs    ten places, 240 px square: px at 8 or more today that are darker with the cure: none ; a px within 30 px of them darker by a code: none
still    on the subject that loses the least today (the lanternfly) at most 0.01 % of the px differ at all
"""
import sys

import cv2
import numpy as np

import common as K
from measure import T, inside, squares

HAIRS = {'dragonfly': [(1600, 4700), (1960, 1900)], 'crossed': [(1580, 780), (7860, 1980)], 'sternocera': [(8100, 1960), (8560, 4350)],
         'scarab': [(2930, 3700), (1540, 3900)], 'lanternfly': [(4060, 240), (3260, 500)]}


def lines(s, arm, base='today'):
    a, b = np.asarray(K.dev(s, base)), np.asarray(K.dev(s, arm))
    ta, tb, off = K.top(s, base), K.top(s, arm), K.top(s, 'off')
    drawn, deep = inside(s, 0), inside(s)
    d = cv2.distanceTransform((~drawn).astype(np.uint8), cv2.DIST_L2, 5)
    out, ok = [], {}
    g = d > 15
    n = int(((ta == 0) & (tb > 0) & g).sum())
    ok['ground'] = n == 0
    w = tb[(ta == 0) & g]
    out.append('ground %s: %d px of the %d that were 0 are not (%.4f %%), the brightest at %d of 255' % ('PASS' if n == 0 else 'FAIL', n, len(w),
               100 * n / len(w), w.max() / 257))
    lit = (K.code(off) >= K.LIT) & deep
    for t, name in ((ta, 'today'), (tb, 'cure')):
        l = lit & (t == 0)
        p, q = 100 * l.sum() / lit.sum(), int(squares(l).max())
        if name == 'cure':
            ok['animal'] = bool(p < .05 and q <= 40)
        out.append('animal %s: %.4f %% lost, worst square %d' % (name if name == 'today' else ('PASS' if ok['animal'] else 'FAIL'), p, q))
    ok['hem'] = True
    for lo, hi in ((0, 5), (5, 20), (20, 60)):
        r = (d > lo) & (d <= hi)
        u, v = a[r].mean() / 257, b[r].mean() / 257
        nu, nv = int((ta[r] > 0).sum()), int((tb[r] > 0).sum())
        p = v - u <= .2 and nv <= nu
        ok['hem'] &= bool(p)
        out.append('hem %s ring %d to %d: mean %.3f, today %.3f ; not black %d, today %d' % ('PASS' if p else 'FAIL', lo, hi, v, u, nv, nu))
    bad = halo = 0
    for x, y in HAIRS[s]:
        u, v = ta[y:y + 240, x:x + 240].astype(int), tb[y:y + 240, x:x + 240].astype(int)
        h = u >= 8 * 257
        bad += int((h & (v < u - 128)).sum())
        near = cv2.dilate(h.astype(np.uint8), K.disc(30)) > 0
        halo += int((near & (v < u - 257)).sum())
    ok['hairs'] = bad == 0 and halo == 0
    out.append('hairs %s: %d lit px darker, %d px round them darker by a code' % ('PASS' if ok['hairs'] else 'FAIL', bad, halo))
    diff = 100 * float((a != b).any(-1).mean())
    if s == 'lanternfly':
        ok['still'] = diff <= .01
    out.append('differs %s: %.4f %% of all px' % ('' if s != 'lanternfly' else 'PASS' if ok['still'] else 'FAIL', diff))
    return out, ok


if __name__ == '__main__':
    arm, text = sys.argv[1], []
    for s in sys.argv[2:] or K.SUBJ:
        o, ok = lines(s, arm)
        text += ['%s: %s' % (s, ', '.join('%s %s' % (k, 'PASS' if v else 'FAIL') for k, v in ok.items()))] + ['  ' + i for i in o]
        print('\n'.join(text[-len(o) - 1:]), flush=True)
    (T / ('lines-%s.txt' % arm)).write_text('\n'.join(text) + '\n', 'utf-8', newline='\n')
