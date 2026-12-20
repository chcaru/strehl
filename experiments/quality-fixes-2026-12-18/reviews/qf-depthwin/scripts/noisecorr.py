"""qf-review-depthwin: is the window's added fine structure texture or noise? The pattern test against the witness.

    python -I noisecorr.py <today> <arm> <plane master> <x,y> [...]

Per 64 px tile: the plane is registered to the arm by phase correlation of log green over 512 px (witness.shift),
then refined by the best normalised correlation of the band-pass (sigma 1.4 to 2.8) over a 192 px region within
+-12 px. Then over the 64 px tile, the normalised correlation of the finest band (sigma 0.7 to 1.4) between the
arm and the plane, today and the plane, and a null (the arm against the plane displaced by 9 px). Texture present
in focus correlates; independent noise does not (null about 0). A selection over a few frames and a single plane
share their frames' noise only if the selection picks this plane, so a correlation can also be shared noise when
the arm's winner at the tile is the witness's own frame: read with the window's interval at the tile.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-depthwin/scripts')
from witness import shift  # noqa: E402

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def lum(m, x, y, w, h):
    return np.asarray(m[y:y + h, x:x + w, :3], dtype=np.float32) @ LUMA


def bp(y, a, b):
    return ndi.gaussian_filter(y, a) - ndi.gaussian_filter(y, b)


def ncc(a, b):
    a = a - a.mean()
    b = b - b.mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-30))


def main():
    mt, ma, mp = (tifffile.memmap(p, mode='r') for p in sys.argv[1:4])
    print('today %s, arm %s, plane %s' % tuple(sys.argv[1:4]))
    for spec in sys.argv[4:]:
        x, y = (int(v) for v in spec.split(','))
        dx, dy, pk = shift(ma, mp, x + 32, y + 32)
        R, S = 384, 12
        rx, ry = x + 32 - R // 2, y + 32 - R // 2
        ref = bp(lum(ma, rx, ry, R, R), 1.4, 2.8)
        best = (-2, 0, 0)
        big = lum(mp, rx + dx - S, ry + dy - S, R + 2 * S, R + 2 * S)
        bb = bp(big, 1.4, 2.8)
        for oy in range(-S, S + 1):
            for ox in range(-S, S + 1):
                c = ncc(ref, bb[S + oy:S + oy + R, S + ox:S + ox + R])
                if c > best[0]:
                    best = (c, ox, oy)
        c2, ox, oy = best
        px, py = x + dx + ox, y + dy + oy
        pad = 8
        A = bp(lum(ma, x - pad, y - pad, 64 + 2 * pad, 64 + 2 * pad), 0.7, 1.4)[pad:-pad, pad:-pad]
        Tt = bp(lum(mt, x - pad, y - pad, 64 + 2 * pad, 64 + 2 * pad), 0.7, 1.4)[pad:-pad, pad:-pad]

        def plane_at(qx, qy):
            return bp(lum(mp, qx - pad, qy - pad, 64 + 2 * pad, 64 + 2 * pad), 0.7, 1.4)[pad:-pad, pad:-pad]

        # +-1 px slack for the integer registration, the same slack for the null
        best_a, best_t, best_n, Pbest = -2.0, -2.0, -2.0, None
        for ey in (-1, 0, 1):
            for ex in (-1, 0, 1):
                P = plane_at(px + ex, py + ey)
                ca = ncc(A, P)
                if ca > best_a:
                    best_a, Pbest = ca, P
                best_t = max(best_t, ncc(Tt, P))
                best_n = max(best_n, ncc(A, plane_at(px + 9 + ex, py + 9 + ey)))
        print('  tile (%d, %d): registration peak %.2f, band-2 correlation %.2f over %d px at %+d,%+d; finest band rms '
              'today %.5f arm %.5f plane %.5f; correlation arm-plane %.2f, today-plane %.2f, null %.2f' % (
                  x, y, pk, c2, R, dx + ox, dy + oy, Tt.std(), A.std(), Pbest.std(), best_a, best_t, best_n))


if __name__ == '__main__':
    main()
