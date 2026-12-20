"""qf-depthwin: pass lines 1 to 3 on the ladder (masters of one framing: the same pinned warp map), and their
failing inputs.

    python -I lines.py <today master> <arm master> [...]        every master against the first
    python -I lines.py control <today master>                  line 2's failing input (line 3's: the review's
                                                                Lw5 master through window-measure.py)

Line 1: the band edge (5500, 4760, 80 x 230) over flat control 1 (4080, 5320, 80 x 230), the review's any-colour
speckle rule (wfspeckle.detect), per 10 000 px. Line 2: the stripe's median and 99th percentile luma in the body
(5340, 4770, 128 x 128) and beside the band (5380, 4740, 60 x 250), as a ratio to the first master. Line 3:
magenta px (the review's rule) within radius 20 of (4849, 4809).
"""
import sys

import numpy as np
import tifffile

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-depthwin2/scripts')
from wfspeckle import detect, read  # noqa: E402

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
EDGE, FLAT = (5500, 4760, 80, 230), (4080, 5320, 80, 230)
STRIPES = {'body': (5340, 4770, 128, 128), 'beside': (5380, 4740, 60, 250)}


def speck(m, box):
    sa, sg = detect(read(m, *box))
    return 1e4 * sa.mean(), 1e4 * sg.mean()


def stripe(a):
    y = a @ LUMA
    return float(np.median(y)), float(np.percentile(y, 99))


def magenta(m, cx=4849, cy=4809, r=20):
    a = np.asarray(m[cy - r:cy + r + 1, cx - r:cx + r + 1]).astype(np.float64)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(-1)
    plateau = (np.abs(R - G) < 1e-3) & (np.abs(B - G) < 1e-3) & (mx > 1)
    return int(((mx > 1) & ~plateau & (G < 0.85 * (R + B) / 2)).sum())


def box(m, b, scale=1.0):
    x, y, w, h = b
    return np.asarray(m[y:y + h, x:x + w]).astype(np.float32) * np.float32(scale)


def report(path, ref_levels=None, scale=1.0, label=None):
    m = tifffile.memmap(path, mode='r')
    e, f = speck(m, EDGE), speck(m, FLAT)
    lv = {k: stripe(box(m, b, scale)) for k, b in STRIPES.items()}
    rat = ''
    if ref_levels:
        rat = ' ratio to the first: ' + ', '.join('%s median %.3f p99 %.3f' % (
            k, lv[k][0] / ref_levels[k][0], lv[k][1] / ref_levels[k][1]) for k in lv)
    print('%s\n  line 1: edge any %.0f green %.0f; flat1 any %.0f green %.0f; edge / flat1 (any) %.3f\n'
          '  line 2: %s%s\n  line 3: magenta px %d' % (
              label or path, e[0], e[1], f[0], f[1], e[0] / max(f[0], 1e-9),
              ', '.join('%s median %.3f p99 %.2f' % (k, *v) for k, v in lv.items()), rat, magenta(m)))
    return lv


if __name__ == '__main__':
    if sys.argv[1] == 'control':
        ref = report(sys.argv[2], label='today')
        report(sys.argv[2], ref, scale=0.9, label='control: today, stripe boxes scaled by 0.9 (line 2 must fail)')
    else:
        ref = report(sys.argv[1])
        for p in sys.argv[2:]:
            report(p, ref)
