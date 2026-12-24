"""Crops of masters at places given in the upright picture (the master turned a quarter to the left).

    python -B look.py <out.png> <half width px> <times> <gain or auto> <arm,arm,...> x,y [x,y ...]

upright[uy, ux] = master[ux, 9503 - uy]. One row a place, one column an arm. The gain is one number a row (auto: the first arm's 99 % goes to 0.8),
then a power of 1 / 2.2. Nearest pixel when enlarged.
"""
import sys

import cv2
import numpy as np
import tifffile

N = 'G:/strehl-work/qf-c27/masters/'
ARMS = {'ci': N + 'cyphogastra-night/installed', 'cr': N + 'cyphogastra-night/ring-hits', 'cf': N + 'cyphogastra-night/ring-floor-hits',
        'bi': 'C:/strehl-scratch/impl/qf-sternocera/stage-c/out/A', 'bf': N + 'black-jewel-beetle/ring-floor-hits'}
W = 9504


def path(a):
    return ARMS.get(a, a) + '/master.tiff'


def crop(p, ux, uy, s):
    """The square of half width s round the upright place, upright, h x w x 3, linear."""
    m = tifffile.memmap(p, mode='r')
    y, x = ux, W - 1 - uy
    return np.rot90(np.asarray(m[y - s:y + s, x - s + 1:x + s + 1])).astype(np.float32)


def show(v, gain):
    return (np.clip(v * gain, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8)


def main():
    out, s, t, g, arms = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5].split(',')
    rows = []
    for q in sys.argv[6:]:
        ux, uy = map(int, q.split(','))
        v = [crop(path(a), ux, uy, s) for a in arms]
        gain = .8 / np.percentile(v[0], 99) if g == 'auto' else float(g)
        r = []
        for a, c in zip(arms, v):
            i = cv2.resize(show(c, gain), None, fx=t, fy=t, interpolation=cv2.INTER_NEAREST)[..., ::-1].copy()
            cv2.putText(i, '%s %d,%d x%.0f' % (a[-12:], ux, uy, gain), (4, 14), 0, .45, (255, 255, 255), 1, cv2.LINE_AA)
            r.append(np.pad(i, ((2, 2), (2, 2), (0, 0)), constant_values=90))
        rows.append(np.hstack(r))
    cv2.imwrite(out, np.vstack(rows))


if __name__ == '__main__':
    main()
