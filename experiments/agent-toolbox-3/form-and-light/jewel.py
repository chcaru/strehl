"""The newest beetle: the lamps' two patches taken down, then its shell in a light that was chosen.

    python jewel.py whole            every arm at 1/2, 1,600 px high
    python jewel.py crop X Y         native 400 px of the same arms (upright master px)

captured   the master, its ground keyed to 0 by the form's own outline
calm       the two patches taken down (a gain on the shell only, never over 1.3). No light added
one, two   calm + the light one or two soft lamps would send back: no guessed relief, the captured fine structure only dims or brightens it
quiet      as two, at less than half its power: the arm meant to pass for a photograph
relief     the first picture's arm: the captured fine structure also read as height (a guess)"""
import sys

import numpy as np

import light as lt
from kit import OUT, row, save, show, small
from scene import Scene, glow, law

EV = 2.6
# blue over green 0.38 and 1.06 were read from its two reflections (round 2, relight.json); the angles 16.2 and 25.6 are half the zeniths check.py finds for the two lamps.
# The outer two colours are DRAWN ON along the same way.
COLOUR = law([7, 16.2, 25.6, 38], [[.35, 1, .12], [.03, 1, .38], [.0, .95, 1.0], [.10, .55, 1.5]], white=.05)
ONE = 1.2 * glow(42, 155, 14, 45) + .10 * glow(70, -20, 8, 50)
TWO = glow(44, 165, 13, 38) + .7 * glow(46, 12, 11, 34)
WIDE = 1.3 * glow(45, 155, 20, 50) + .16 * glow(72, -20, 8, 60)


def beetle(level=4):
    return Scene('st', lam=30.0, seam=True, level=level)


def shell(s):
    """Green to blue skin, not the orange legs: a mask by the colour of the light round each place."""
    a = s.blur(s.light, 56)
    return lt.step(a[..., 1] / np.maximum(a[..., 0], 1e-6), .85, 1.25)[..., None]


def calm(s, q):
    return s.light * (1 + (np.minimum(s.even(.2), 1.3) - 1) * q)


def sheen(s, q, around, power=.05, texture=1.0, tilt=0.0, lobe=4):
    return s.shine(around, lobe=lobe, s=6, grain=tilt, law=COLOUR) * 2 ** np.clip(s.grain() * texture, -3, 2.4)[..., None] * q * power


def arms(s, only=None):
    k, q = s.matte(), shell(s)
    c = calm(s, q)
    f = dict(captured=lambda: s.light * k, calm=lambda: c * k, one=lambda: (c + sheen(s, q, ONE)) * k, two=lambda: (c + sheen(s, q, TWO, .045)) * k,
             quiet=lambda: (c + sheen(s, q, TWO, .02)) * k,
             relief=lambda: (c + sheen(s, q, WIDE, .075, .8, .45)) * k)
    return {n: f[n]() for n in only or f}


if __name__ == '__main__':
    s = beetle()
    if sys.argv[1] == 'whole':
        for n, v in arms(s.at(2)).items():
            save(f'{OUT}/jewel-{n}.jpg', small(show(v, EV), 1800), 93)
        a = arms(s.at(2), ['captured', 'quiet', 'two'])
        save(f'{OUT}/jewel-three.jpg', row([small(show(v, EV), 1500) for v in a.values()]), 93)
    else:
        x, y = int(sys.argv[2]), int(sys.argv[3])
        s = s.at(1, (x, y, 400, 400))
        save(f'{OUT}/jewel-crop-{x}-{y}.png', row([show(q, EV)[s.cut] for q in arms(s).values()]))
