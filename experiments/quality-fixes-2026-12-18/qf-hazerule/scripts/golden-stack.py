"""A made stack through prep.py's fold and the node form of slots.py: golden bands for `BandMerge` with the rule on.

    python -B golden-stack.py ../../../../crates/strehl-core/src/pyramid-relative-evidence-golden.txt        (from this folder)

The stack is made by a formula in whole numbers over a power of two, the same in pyramid-relative-evidence-tests.rs, so no picture needs storing: 12
planes of 160 x 128, 2 bands (the first is the luma). Dark texture is sharp at plane 3; a bright thing in the middle is sharp at plane 11 and a wide disc
at plane 3. The top 48 rows have no texture, so that part of the picture is on the ramp. Written: the selected coefficients of levels 2 to 4 (4 is the
base), both bands, as bits of f32.
"""
import sys

import numpy as np
import torch

sys.dont_write_bytecode = True
import prep as Q  # noqa: E402
import slots as N  # noqa: E402

FRAMES, W, H = 12, 160, 128
BETA, P = [.55, .15, .04, .01], 4.
Q.NB = 4
M = 0xffffffff


def draw(c):
    y, x = np.mgrid[0:H, 0:W].astype(np.uint64)
    h = ((x * 73856093) ^ (y * 19349663) ^ np.uint64(c * 83492791 & M)) & M
    h = h * 2654435761 & M
    h ^= h >> np.uint64(15)
    h = h * 2246822519 & M
    h ^= h >> np.uint64(13)
    return (h >> np.uint64(22)).astype(np.int64)


def frame(j, c):
    """band c of plane j, DN"""
    texture = draw(c) * [16, 8, 4, 2, 1][min(abs(j - 3), 4)]
    y, x = np.mgrid[0:H, 0:W].astype(np.int64)
    texture[:48] = 0
    r = 4 + 3 * abs(j - 11)
    disc = np.where((x - 80) ** 2 + (y - 64) ** 2 <= r * r, 60000 // (r * r), 0)
    return (torch.from_numpy(((40 + disc) * 256 + texture + 4 * (draw(100 + 2 * j + c) - 511)).astype(np.float32)) / 256)


def fold():
    n = FRAMES
    P_ = {}
    for j in range(n):
        s = torch.stack([frame(j, 0), frame(j, 1)])
        var = 1 + s[:1].clamp(min=0) / 2
        gl, gv, bs = Q.lap(Q.gauss(s[:1])), Q.gauss(var), Q.lap(Q.gauss(s))
        ev = None
        for k in range(Q.NB):
            e = Q.blur5(gl[k] ** 2, 1)
            bv = BETA[k] * gv[k].clamp(min=0)
            unit = bv.clamp(min=1.)
            ev = e / unit if ev is None else 2 * Q.blur5(ev, 2) + e / unit
            floor = Q.GATE * bv
            ex = (unit * ev / (2 ** (k + 1) - 1) - floor).clamp(min=0)
            x = ex / floor.clamp(min=1.) / Q.SNR
            w = torch.where(ex > 0, torch.exp((P * torch.log(x.clamp(min=1e-38))).clamp(-60, 80)), torch.zeros_like(x))
            if k == 0:
                g = ev
                for q in range(1, Q.NB + 1):
                    g = Q.blur5(g, 2)
                    P_.setdefault('e0_%d' % q, []).append(g[0])
            P_.setdefault('W%d' % k, []).append(w[0])
            P_.setdefault('L%d' % k, []).append(bs[k])
        P_.setdefault('L%d' % Q.NB, []).append(bs[Q.NB])
    P_ = {k: torch.stack(v) for k, v in P_.items()}
    for q in range(Q.NB + 1):
        P_['blend%d' % q] = torch.ones(P_['L%d' % q].shape[2:])
    return P_


if __name__ == '__main__':
    data = fold()
    on, off = N.bands(data, N.III, levels='234'), N.bands(data, N.III, levels='')
    hexes = lambda v: ' '.join('%08x' % (int(x) & 0xffffffff) for x in v.contiguous().view(torch.int32).flatten().tolist())  # noqa: E731
    o = ['# Made by experiments/quality-fixes-2026-12-18/qf-hazerule/scripts/golden-stack.py. Bits of f32, hexadecimal.']
    for q, (a, b) in enumerate(zip(on, off), 2):
        m = data['e0_%d' % q].amax(0) / Q.GATE
        print('level %d: %s, bands %.2f DN rms, the rule moves them by %.3f rms, %.2f at most; ramp 0 at %d places, on it %d, 1 at %d' % (
            q, tuple(a.shape), a.square().mean().sqrt(), (a - b).square().mean().sqrt(), (a - b).abs().max(), (m <= .7).sum(), ((m > .7) & (m < 1.4)).sum(), (m >= 1.4).sum()))
        for c in range(2):
            o += ['level %d band %d row %d %s' % (q, c, y, hexes(a[c, y])) for y in range(a.shape[1])]
    open(sys.argv[1], 'w', encoding='ascii', newline='\n').write('\n'.join(o) + '\n')
