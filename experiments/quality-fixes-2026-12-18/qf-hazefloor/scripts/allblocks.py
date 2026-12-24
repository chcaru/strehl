"""The floor's share of the rule's gain over all textured blocks and over the firm ones, and what the loose blocks are.

    python -B allblocks.py <meas folder> <tag>:<scan folder> ...        after meas.py; about 2 GB each

`kept` = (default - floor) / (default - rule), once from the medians, once from the means of E held at 1.5. Loose: the reference finds other detail or other light over a large
patch than over a small one (measure.py), so its "sharp plane" is not certain. `spread` is the captured contrast; `next` the share of blocks whose reference is brighter by half
than the median light of the firm blocks within 5 blocks: there the reference itself is likely to be another depth's light."""
import pathlib
import sys

import cv2
import numpy as np

O = pathlib.Path(sys.argv[1])
H, W, N = 3168, 4752, 16
G = lambda v, q: cv2.GaussianBlur(v, (0, 0), q)  # noqa: E731
band = lambda v: G(v, .7) - G(v, 4)  # noqa: E731
blk = lambda v: v.reshape(H // N, N, W // N, N).transpose(0, 2, 1, 3).reshape(H // N, W // N, -1)  # noqa: E731
green = lambda q: np.array(q if q.ndim == 2 else q[1], np.float32)  # noqa: E731
for q in sys.argv[2:]:
    tag, S = q.split(':', 1)
    a, b = (np.load(O / ('whole-%s-%s.npz' % (tag, n))) for n in ('rule', 'floor'))
    r, s = (green(np.load(pathlib.Path(S) / n, mmap_mode='r')) for n in ('refc.npy', 'refc6.npy'))
    br = band(r)
    sR = np.sqrt((blk(br).astype(np.float64) ** 2).mean(-1))
    E = np.sqrt((blk(band(s) - br).astype(np.float64) ** 2).mean(-1)) / np.maximum(sR, 1e-9)
    dl = np.abs(blk(s).mean(-1) / np.maximum(blk(r).mean(-1), 1e-6) - 1)
    tex, mR = a['tex'], a['mR']
    firm = tex & (E < .15) & (dl < .03)
    loose = tex & ~firm
    e = [a['e0'], a['e1'], b['e1']]
    fail = e[0] > .5
    # light of the firm neighbours, a median over 11 x 11 blocks
    pad = np.pad(np.where(firm, mR, np.nan), 5, constant_values=np.nan)
    view = np.lib.stride_tricks.sliding_window_view(pad, (11, 11)).reshape(*mR.shape, -1)
    with np.errstate(all='ignore'):
        import warnings
        warnings.simplefilter('ignore')
        near = np.nanmedian(view, -1)
    print(tag)
    for n, k in (('all textured', tex), ('all, default fails', tex & fail), ('firm, default fails', firm & fail), ('loose, default fails', loose & fail)):
        me, av = [np.median(v[k]) for v in e], [np.minimum(v[k], 1.5).mean() for v in e]
        kept = lambda v: 100 * (v[0] - v[2]) / (v[0] - v[1]) if abs(v[0] - v[1]) > 1e-6 else float('nan')  # noqa: E731
        z = k & np.isfinite(near)
        print('   %-22s %6d | median E %.3f, %.3f, %.3f, kept %4.0f %% | mean E %.4f, %.4f, %.4f, kept %4.0f %% | contrast %.3f, reference over 1.5 times its firm neighbours\' light %.0f %%' % (
            n, k.sum(), *me, kept(me), *av, kept(av), np.median((sR / np.maximum(mR, 1e-9))[k]), 100 * (mR[z] > 1.5 * near[z]).mean()))
    lost = loose & (e[2] - e[1] > .1)
    z = lost & np.isfinite(near)
    print('   loose blocks worse by 0.1 with the floor than with the rule: %d; better: %d; of the worse ones the reference is over 1.5 times its firm neighbours\' light in %.0f %% (of all loose blocks %.0f %%)' % (
        lost.sum(), (loose & (e[1] - e[2] > .1)).sum(), 100 * (mR[z] > 1.5 * near[z]).mean() if z.any() else 0, 100 * (mR[loose & np.isfinite(near)] > 1.5 * near[loose & np.isfinite(near)]).mean()))
    j = np.argsort(-np.where(loose, e[2] - e[1], -9).ravel())[:6]
    print('   worst of them: ' + '; '.join('%d,%d (%.2f, %.2f, %.2f; %.0f DN, firm neighbours %.0f)' % (x * 32 + 16, y * 32 + 16, *(v[y, x] for v in e), mR[y, x] * 15872, near[y, x] * 15872) for y, x in zip(*np.unravel_index(j, tex.shape))))
