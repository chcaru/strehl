"""The green-pair metric for four-plane (Bayer) masters: an offset between the two green sites.

At each green site s, e(s) = G(s) - mean of its four diagonal green neighbours. A linear field
reads 0; an offset G1 = f + d, G2 = f reads +d at G1 and -d at G2; curvature reads the same sign
at both and cancels in pair(s) = sign(s) * e(s), sign +1 on G1 rows and -1 on G2 rows.
Blind spot (as period2.py): a sharp real edge or thin line reads as structure in every arm.
Greens sit at x + y odd (the decoder accepts RGGB only).

  python green-pair.py control
  python green-pair.py box <tag> x0 y0 x1 y1 [...]     mean pair / level, |8-site-coherent| / level
  python green-pair.py map <tag> [--block 16] [--phase odd|even|auto]   census over 3 / 6 / 12 % of level
`auto` (`phase`) is NOT reliable: on the green scarab and two native stacks it chose `even`, because
Malvar's green at a red or blue site carries that colour's Laplacian; RGGB puts greens at x+y odd.
"""
import sys

import numpy as np
from scipy import ndimage as ndi

import period2 as p2


def pair(G, origin=(0, 0), g1_odd_x=True):
    """Signed pair map on the full grid (0 off the green lattice). Green sites: x + y odd when
    g1_odd_x (RGGB/BGGR: G1 at (1, 0)), else x + y even (GRBG/GBRG: G1 at (0, 0))."""
    h, w = G.shape
    x = np.arange(w)[None, :] + origin[0]
    y = np.arange(h)[:, None] + origin[1]
    green = ((x + y) % 2 == 1) if g1_odd_x else ((x + y) % 2 == 0)
    k = np.array([[.25, 0, .25], [0, 0, 0], [.25, 0, .25]], np.float32)
    e = G - ndi.convolve(G, k, mode='nearest')
    sign = np.where(y % 2 == 0, 1.0, -1.0).astype(np.float32)
    return np.where(green, e * sign, 0.0).astype(np.float32), green


def phase(G):
    """True when the measured greens sit at x + y odd: there the green is not the mean of its
    four neighbours (Malvar's interpolated greens at R/B sites are close to it)."""
    k = np.array([[0, .25, 0], [.25, 0, .25], [0, .25, 0]], np.float32)
    r = np.abs(G - ndi.convolve(G, k, mode='nearest'))
    yy, xx = np.indices(G.shape)
    odd = (xx + yy) % 2 == 1
    return float(r[odd].mean()) > float(r[~odd].mean())


def box_line(tag, box, pad=8, odd=True):
    x0, y0, x1, y1 = box
    a = p2.load(tag, (x0 - pad, y0 - pad, x1 + pad, y1 + pad))
    G = a[..., 1]
    if odd is None:
        odd = phase(G)
    pm, green = pair(G, (x0 - pad, y0 - pad), odd)
    sl = (slice(pad, -pad), slice(pad, -pad))
    lv = float(G[sl][green[sl]].mean())
    coh = ndi.uniform_filter(pm, 8)[sl] * 2  # half the sites in a window are green
    return lv, float(pm[sl][green[sl]].mean() / lv), float(np.abs(coh).mean() / lv), odd


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'control':
        yy, xx = np.indices((64, 64)).astype(np.float32)
        green = (xx + yy) % 2 == 1
        for name, G in (('flat', np.ones((64, 64))), ('ramp x+y', 1 + 0.01 * xx + 0.02 * yy),
                        ('exp falloff 16 %/px', np.exp(-0.16 * xx)), ('bowl', 1 + 1e-3 * ((xx - 32) ** 2 + (yy - 32) ** 2)),
                        ('flat + 5 % G1', np.where(green & (yy % 2 == 0), 1.05, 1.0)),
                        ('exp falloff + 5 % G1', np.exp(-0.16 * xx) * np.where(green & (yy % 2 == 0), 1.05, 1.0))):
            G = G.astype(np.float32)
            pm, g = pair(G)
            sl = (slice(4, -4), slice(4, -4))
            print('%-24s pair/level %+.4f (phase found odd: %s)'
                  % (name, float((pm[sl][g[sl]] / G[sl][g[sl]]).mean()), phase(G)))
    elif mode == 'box':
        tag = sys.argv[2]
        v = [int(t) for t in sys.argv[3:]]
        for i in range(0, len(v), 4):
            lv, m, c, odd = box_line(tag, v[i:i + 4])
            print('%s %s  G level %.4f  pair %+.4f  |coherent| %.4f  (greens at x+y %s)'
                  % (tag, v[i:i + 4], lv, m, c, 'odd' if odd else 'even'))
    elif mode == 'map':
        tag = sys.argv[2]
        blk = int(sys.argv[sys.argv.index('--block') + 1]) if '--block' in sys.argv else 16
        G = p2.load(tag)[..., 1]
        want = sys.argv[sys.argv.index('--phase') + 1] if '--phase' in sys.argv else 'odd'
        odd = phase(G[:2048, :2048]) if want == 'auto' else want == 'odd'
        pm, green = pair(G, (0, 0), odd)
        h, w = G.shape
        hh, ww = h // blk, w // blk
        lv = np.where(green, G, 0)[:hh * blk, :ww * blk].reshape(hh, blk, ww, blk).sum((1, 3))
        n = green[:hh * blk, :ww * blk].reshape(hh, blk, ww, blk).sum((1, 3))
        lv = lv / n
        b = pm[:hh * blk, :ww * blk].reshape(hh, blk, ww, blk).sum((1, 3)) / n
        r = b / np.maximum(lv, 1e-3)
        np.save(p2.OUT + tag + '/pairmap.npy', r.astype(np.float32))
        print('%s greens at x+y %s; blocks of %d px over 3 / 6 / 12 %% of level: %d %d %d   (%d blocks)'
              % (tag, 'odd' if odd else 'even', blk, (np.abs(r) > .03).sum(), (np.abs(r) > .06).sum(),
                 (np.abs(r) > .12).sum(), r.size))
        idx = np.argsort(np.abs(r).ravel())[::-1][:12]
        print('   worst blocks (x, y, pair):', [(int(i % ww) * blk, int(i // ww) * blk, round(float(r.ravel()[i]), 3)) for i in idx])
