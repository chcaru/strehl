"""Bend: move each plane by an amount that grows with its depth, then let the fold choose as always. No depth map is made or needed.

    python -B bend.py IN.txt OUT.txt --shift X Y --scale K --about Z0 [--centre CX CY]

A warp map is a text file the shipping program reads (STREHL_WARPMAP), so a bend is a new map, and the render is the product's own.
--shift: half-size pixels a plane (a view from the side). --scale: relative size a plane (a nearer or a farther point of view), about
--centre in half-size pixels from the middle of the frame. --about: the plane that stays where it is.
"""
import argparse
import struct

import numpy as np


def bend(src, dst, shift=(0., 0.), scale=0., about=None, centre=(0., 0.)):
    num = lambda q: struct.unpack('>d', bytes.fromhex(q))[0]      # noqa: E731
    lines = open(src, encoding='utf-8').read().split('\n')
    idx = [int(x.split()[0]) for x in lines if x[:1].isdigit() and ' placed ' in x]
    z0 = np.mean([min(idx), max(idx)]) if about is None else about
    for i, x in enumerate(lines):
        w = x.split()
        if len(w) < 6 or not w[0].isdigit() or w[1] != 'placed':
            continue
        a, b = complex(num(w[2]), num(w[3])), complex(num(w[4]), num(w[5]))
        d = int(w[0]) - z0
        s, c = 1 + scale * d, complex(*centre)
        t = complex(*shift) * d + c - s * c
        a2, b2 = a * s, a * t + b
        h = [struct.pack('>d', v).hex() for v in (a2.real, a2.imag, b2.real, b2.imag)]
        lines[i] = '%s placed %s # g=%+.6e rot=%+.6e dx=%+.4f dy=%+.4f' % (w[0], ' '.join(h), a2.real - 1, a2.imag, b2.real, b2.imag)
    open(dst, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('src'), p.add_argument('dst')
    p.add_argument('--shift', nargs=2, type=float, default=(0, 0)), p.add_argument('--scale', type=float, default=0)
    p.add_argument('--about', type=float), p.add_argument('--centre', nargs=2, type=float, default=(0, 0))
    a = p.parse_args()
    bend(a.src, a.dst, a.shift, a.scale, a.about, a.centre)
