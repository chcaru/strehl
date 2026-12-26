"""h2: why the second beetle's rim is torn. The finishing agent's rule for its matte, worked out again on crops from its own arrays, with the
allowance for the glow of a bright thing and without it. If the glow allowance tears the rim, the line is straight without it.

Printed for every 80 rows along the rim: how much the cut's place jumps from row to row (its spread and the most, px, after a smooth line
is taken off), for the saved matte, for the rule as it was, without the allowance; and the light under what was cut."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hunt import OUT, mat                     # noqa: E402
import cv2                                    # noqa: E402
import numpy as np                            # noqa: E402

D = 'G:/strehl-work/agent-develop-cyphogastra/m/floor/'
DN = 14848.
disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)


def rule(x, y, w, h, share=.02):
    """matte.py's 'lit' on a crop: the light over its three floors, less `share` of the brightest light round there."""
    q = np.load(D + 'quarter.npy', mmap_mode='r')
    X, Y = x // 4 - 24, y // 4 - 24
    c = np.array(q[Y:Y + h // 4 + 48, X:X + w // 4 + 48])
    top = g(cv2.dilate(np.clip(c[..., :2].max(-1), 0, 4000), disc(3)), 4)
    glow = np.minimum(np.maximum(share * top - .5, 0), 25)
    glow = cv2.resize(glow, None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR)[96:96 + h, 96:96 + w]
    a = g(np.clip(mat.linear('second', x - 8, y - 8, w + 16, h + 16) * DN, -5, 60), 1.1)[8:-8, 8:-8]
    return np.maximum(np.maximum(a[..., 0] - 3.6, a[..., 1] - 4.2), .7 * (a[..., 2] - 7.)) - glow, glow


def ragged(m):
    """m: rows of a mask whose animal is at the right. The first px of the run that reaches the right side, row by row."""
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, disc(3)) > 0
    e = np.array([m.shape[1] - (int(np.argmin(r[::-1])) if not r.all() else m.shape[1]) for r in m], float)
    k = np.arange(len(e))
    r = e - np.polyval(np.polyfit(k, e, 2), k)
    return 'spread %4.1f, most %4.1f' % (np.median(np.abs(r - np.median(r))) * 1.4826, np.abs(r).max()), e


if __name__ == '__main__':
    mat.guard()
    al = np.load(D + 'alpha.npy', mmap_mode='r')
    for y in range(5520, 6400, 80):
        x = int(1925 + (y - 5520) * .16) // 4 * 4          # the seam of light runs from 2010 at 5500 to 2140 at 6350: the crop follows it
        w, h = 96, 80
        s, glow = rule(x, y, w, h)
        s0 = rule(x, y, w, h, 0)[0]
        a = np.asarray(al[y:y + h, x:x + w]) > 127
        li = mat.linear('second', x, y, w, h).max(-1) * DN
        lost = ~a & (s0 > 1.8)
        (ra, ea), (r1, _), (r0, e0) = ragged(a), ragged(s > 1.8), ragged(s0 > 1.8)
        print(x, y, '| saved', ra, '| rule', r1, '| no allowance', r0, '| cut in by %.0f px' % np.median(ea - e0), '| lost px %d, light %.1f DN, ground %.1f, allowance %.0f' % (
            lost.sum(), np.median(li[lost]) if lost.any() else 0, np.median(li[:, :10]), np.median(glow[lost]) if lost.any() else 0), flush=True)
