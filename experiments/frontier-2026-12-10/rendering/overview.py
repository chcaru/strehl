"""Whole-picture reductions of the product's default SDR view (box 6 in scene-linear, then the display path)
and the tonal statistics of the subject in placed units."""
import sys
import numpy as np
import rl

for name in sys.argv[1:]:
    m = rl.Master(rl.SCRATCH / 'm' / name / 'master.tiff')
    f = 6
    H, W = m.H // f * f, m.W // f * f
    small = np.zeros((H // f, W // f, 3), np.float32)
    for y0 in range(0, H, f * 64):
        blk = np.asarray(m.px[y0:y0 + f * 64, :W], np.float32)
        hh = blk.shape[0] // f
        small[y0 // f:y0 // f + hh] = blk[:hh * f].reshape(hh, f, W // f, f, 3).mean((1, 3))
    np.save(rl.SCRATCH / ('%s-small6.npy' % name), small)
    rl.png(rl.SHARED / ('%s-default-overview-box6.png' % name), m.display(small))
    p = m.place(small)
    y = rl.luma(p)
    mx = p.max(-1)
    subj = y > 0.004
    q = np.percentile(y[subj], [1, 5, 25, 50, 75, 95, 99, 99.9, 99.99])
    print(name, 'baseline', m.baseline, 'limit %.3f' % m.limit())
    print('  subject share %.3f; placed luminance pct 1/5/25/50/75/95/99/99.9/99.99: %s' % (subj.mean(), ' '.join('%.4f' % v for v in q)))
    print('  share of subject with max channel over the shoulder knee 0.8: %.4f; over 1: %.4f; over 2: %.5f; over 4: %.5f; max %.1f'
          % ((mx[subj] > 0.8).mean(), (mx[subj] > 1).mean(), (mx[subj] > 2).mean(), (mx[subj] > 4).mean(), mx.max()))
    full = np.asarray(m.px[::7, ::7], np.float32)
    pf = m.place(full)
    mf = pf.max(-1)
    sf = rl.luma(pf) > 0.004
    print('  native samples (every 7th): over knee %.4f over 1 %.4f over 2 %.5f over 4 %.5f over 8 %.6f max %.1f'
          % ((mf[sf] > 0.8).mean(), (mf[sf] > 1).mean(), (mf[sf] > 2).mean(), (mf[sf] > 4).mean(), (mf[sf] > 8).mean(), mf.max()))
