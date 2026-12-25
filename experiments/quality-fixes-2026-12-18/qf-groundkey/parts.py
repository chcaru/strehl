"""Which part of the key takes the animal: the key's port, one part switched at a time.

    python parts.py        tables/parts.txt

First the port is held against the program: the px that it calls ground wholly must be the px that are exactly 0.
Arms: share of the lit animal that goes to exact black, and share of the ground (60 px clear of the outline) that is exactly black. The
threshold stays today's number unless the arm says otherwise.
"""
import cv2
import numpy as np

import common as K
from measure import T, inside, squares


def tell(name, m, lit, a, g, more=''):
    b = m >= 1
    lost = b & lit & a
    n = (lit & a).sum()
    dim = lit & a & (m > 0) & ~b
    return '  %-34s animal %.4f %%, worst square %4d ; dimmed %.3f %% ; ground black %.3f %% %s' % (
        name, 100 * lost.sum() / n, squares(lost).max(), 100 * dim.sum() / n, 100 * (b & g).sum() / g.sum(), more)


out = []
for s in K.SUBJ:
    y, k = K.lum(s), K.key_of(s)
    ped, thr = k['pedestal'], k['threshold']
    off, on = K.top(s, 'off'), K.top(s, 'on')
    lit = K.code(off) >= K.LIT
    a = inside(s)
    g = K.up(cv2.dilate(np.load(K.W / 'prep' / (s + '-animal.npy')).astype(np.uint8), K.disc(15)), 4) == 0
    b = K.light(y, ped)
    d = K.spread(b)
    m = K.member(d, thr)
    z = on == 0
    out += ['%s: pedestal %.2f DN, threshold %.2f DN over it' % (s, ped * K.DN, thr * K.DN),
            '  port against the program: black in both %d px, only the program %d, only the port %d (inside the animal %d and %d)'
            % ((z & (m >= 1)).sum(), (z & (m < 1)).sum(), (~z & (m >= 1)).sum(), (z & (m < 1) & a).sum(), (~z & (m >= 1) & a).sum()),
            tell('today', m, lit, a, g)]
    lost = (m >= 1) & lit & a
    if lost.sum():
        v = b[lost] / thr
        out.append('  the lost px: blurred light over the pedestal, in thresholds: 5 / 50 / 95 %% at %s ; light itself under the pedestal %.1f %%'
                   % (np.percentile(v, [5, 50, 95]).round(2).tolist(), 100 * (y[lost] <= ped).mean()))
    out.append(tell('threshold: no margin (a half)', K.member(d, thr / 2), lit, a, g))
    out.append(tell('threshold: a quarter', K.member(d, thr / 4), lit, a, g))
    b0 = K.light(y, 0.)
    out.append(tell('pedestal not taken off', K.member(K.spread(b0), thr), lit, a, g))
    out.append(tell('pedestal not off, same level', K.member(K.spread(b0), thr + ped), lit, a, g))
    out.append(tell('no feather', K.member(d, thr, 0), lit, a, g))
    out.append(tell('no spread over the 8 px disc', K.member(b, thr), lit, a, g))
    out.append(tell('spread over 24 px', K.member(K.spread(b, 24), thr), lit, a, g))
    out.append(tell('no blur', K.member(K.spread(np.maximum(y - ped, 0)), thr), lit, a, g))
    print('\n'.join(out[-12:]), flush=True)
    del b, b0, d, m
(T / 'parts.txt').write_text('\n'.join(out) + '\n', 'utf-8', newline='\n')
