"""Region-recipe survey: colour just outside the subject's outline in the edge crop (a fringe measure).

  python -I fringe.py <rr out dir> <y> <x>

On each arm's linear master, in the 384 px window at (y, x): the subject mask is luma over 0.08 of the window's 99th
percentile (holes under 3 px closed); the band 1 to 4 px outside it is where a fringe shows. Reported per arm: the band's
mean chroma magnitude sqrt((R-G)^2 + (B-G)^2) over the mean luma of the subject's own 4 px inside the outline (a
fringe's colour against the edge's level), and the band's mean luma over the same (the edge's spread outward).
Both arms share the mask from the first arm, so the same pixels are read. A control: the same measure on the first
arm after moving its red plane 1 px outward (a planted fringe) must read higher.
"""
import sys

import numpy as np
import tifffile
from scipy.ndimage import binary_closing, distance_transform_edt

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
S = 384


def measure(t, band, inside):
    l = t @ LUMA
    c = np.sqrt((t[..., 0] - t[..., 1]) ** 2 + (t[..., 2] - t[..., 1]) ** 2)
    ref = float(l[inside].mean())
    return float(c[band].mean()) / ref, float(l[band].mean()) / ref


def main(out, y, x):
    y, x = int(y), int(x)
    arms = {a: tifffile.imread(out + '/' + a + '/master.tiff').astype(np.float32)[y:y + S, x:x + S, :3]
            for a in ('asis', 'first')}
    l = arms['first'] @ LUMA
    m = binary_closing(l > 0.08 * np.percentile(l, 99), iterations=3)
    dout = distance_transform_edt(~m)
    din = distance_transform_edt(m)
    band = (dout >= 1) & (dout <= 4)
    inside = (din >= 1) & (din <= 4)
    print('band %d px, inside %d px' % (band.sum(), inside.sum()))
    for a, t in arms.items():
        print('%s: chroma outside / edge level %.4f; luma outside / edge level %.4f' % ((a,) + measure(t, band, inside)))
    planted = arms['first'].copy()
    planted[..., 0] = np.roll(planted[..., 0], 1, axis=1)
    print('control (first, red moved 1 px): chroma outside / edge level %.4f' % measure(planted, band, inside)[0])


if __name__ == '__main__':
    main(*sys.argv[1:4])
