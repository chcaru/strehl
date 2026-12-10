"""Optics lane: plant for the 64-px ring estimator on the scarab (how far it compresses a ratio).

  python dense_plant.py <f/8 tag folder of reductions> <capture folder of one chunk> <group index> <out.json>

One four-shot group of tonight's dense f/8 stack is decoded and its two greens assembled exactly as
dense_reduce.py does. Both greens are then blurred by a known Gaussian (0.6 px and 0.4 px, on the
2-D planes), and the same 64-px cross-spectrum rings are measured on the blurred and the unblurred
pair. On the tiles that are in focus in this plane (their fitted B2 best focus within 12 units of
the plane, from the whole stack's reductions) the pooled ring ratio blurred / unblurred is read
against the planted one: the power transfer of the kernel AS SAMPLED (its 2-D transform, averaged
over each ring). Not the continuous Gaussian's formula exp(-4 pi^2 f^2 sigma^2): a Gaussian sampled
at whole pixels is milder than that (0.430 against 0.411 at 0.25 cycles/px for 0.6 px, 0.838
against 0.674 for 0.4 px), and the first run of this plant, which used the formula, read a "bias"
of 5-50 % that was the reference's error.

What it tests: window leakage down a steep spectrum, which lifts the weak arm's high rings and so
pulls any ratio between two apertures toward 1. What it does not test: anything about the object or
the pupil. A blurred copy shares the unblurred one's noise realisation, so this is the estimator's
bias only, not its scatter.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dense_analyse as da  # noqa: E402
import dense_reduce as dr  # noqa: E402
import r1_transfer as rt  # noqa: E402


def sampled_transfer(sigma, n=256):
    """Power transfer of scipy's sampled Gaussian, averaged over each 0.02 ring."""
    imp = np.zeros((n, n))
    imp[0, 0] = 1
    H2 = np.abs(np.fft.fft2(ndimage.gaussian_filter(imp, sigma, mode='wrap'))) ** 2
    fr = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None, :])
    return np.array([H2[(fr >= rt.EDGES[i]) & (fr < rt.EDGES[i + 1])].mean() for i in range(len(rt.CENTRES))])


def main():
    tag, folder, gi, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    a = da.load(tag, 64)
    Z, A, W, ok, step = rt.tile_fits(a)
    G = dr.common.groups(folder)
    g = G[gi]
    zp = float(g['target'])
    tmp = dr.common.SCRATCH / 'tmp' / 'optics-plant'
    cfas, clips = [], []
    for name in g['files']:
        c, k, pattern, meta = dr.common.decode(folder, name, tmp)
        cfas.append(c)
        clips.append(k)
    reg = dr.register.member_residuals(cfas, clips, pattern)
    ga, gb, sa, sb = dr.bands.assemble_greens(cfas, reg['offsets'], pattern)
    cl = np.zeros(ga.shape, bool)
    for k in clips:
        cl |= k[2:-2, 2:-2]
    res = {'plane': zp, 'centres': rt.CENTRES.tolist(), 'sigmas': {}}
    for n in (64, 256):
        p0 = dr.bands._powers(ga, gb, n, 1.0)['prof_cross']
        ny, nx = p0.shape[:2]
        clip = cl[:ny * n, :nx * n].reshape(ny, n, nx, n).mean((1, 3))
        if n == 64:
            use = ok & (np.abs(Z[..., 1] - zp) <= 12) & (clip == 0)
        else:
            b2 = p0[..., 7:14].sum(-1)
            use = (clip == 0) & (b2 >= np.quantile(b2[clip == 0], 0.9))
        print('tile %d px: plane %.0f, tiles used %d' % (n, zp, int(use.sum())), flush=True)
        for s in (0.6, 0.4):
            pb = dr.bands._powers(ndimage.gaussian_filter(ga, s), ndimage.gaussian_filter(gb, s), n, 1.0)['prof_cross']
            read = pb[use].sum(0) / p0[use].sum(0)
            planted = sampled_transfer(s)
            res['sigmas']['%d-%.1f' % (n, s)] = dict(read=read.tolist(), planted=planted.tolist(), tiles=int(use.sum()))
            print('  sigma %.1f px:  f  planted  read  read/planted' % s)
            for r in range(len(rt.CENTRES)):
                if 0.06 < rt.CENTRES[r] < 0.40 and r % 2 == 1:
                    print('     %.2f   %.3f   %.3f   %.2f' % (rt.CENTRES[r], planted[r], read[r], read[r] / planted[r]))
    json.dump(res, open(out, 'w'))


if __name__ == '__main__':
    main()
