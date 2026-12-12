"""Review of lane restore-gear: the 400 px window where an arm darkens the ground beside the subject's outline most
(pixels 1-6 px outside the base's subject mask with (arm - base) under -0.05 of the local subject level), for a
native crop. Prints the top three windows' origins (non-overlapping), counts, and the subject share inside.

  python findplace.py <base tag> <arm tag>
"""
import sys

import numpy as np
from scipy.ndimage import binary_dilation, binary_erosion, uniform_filter

sys.path.insert(0, __import__('pathlib').Path(__file__).resolve().parent.as_posix())
from measure import GROUND_FRAC, master  # noqa: E402


def main(base_tag, arm_tag):
    U = master(base_tag).mean(2)
    top = np.percentile(U[::4, ::4], 99)
    s = U > GROUND_FRAC * top
    s = binary_erosion(binary_dilation(s, iterations=4), iterations=4)
    band = binary_dilation(s, iterations=6) & ~binary_dilation(s, iterations=1)
    num = uniform_filter(np.where(s, U, 0).astype(np.float32), 15)
    den = uniform_filter(s.astype(np.float32), 15)
    lvl = num / np.maximum(den, 1e-6)
    X = master(arm_tag).mean(2)
    bad = band & ((X - U) / np.maximum(lvl, 1e-6) < -0.05)
    px = 400
    cnt = uniform_filter(bad.astype(np.float32), px) * px * px
    h, w = U.shape
    out = []
    c = cnt.copy()
    for _ in range(3):
        y, x = np.unravel_index(np.argmax(c), c.shape)
        y0, x0 = int(max(0, min(h - px, y - px // 2))), int(max(0, min(w - px, x - px // 2)))
        out.append((y0, x0, float(c[y, x]), float(s[y0:y0 + px, x0:x0 + px].mean())))
        c[max(0, y - px):y + px, max(0, x - px):x + px] = 0
    for y0, x0, n, sh in out:
        print('origin y %d x %d: %d darkened outline pixels; subject share %.2f' % (y0, x0, n, sh))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
