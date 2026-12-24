"""The control the lane lacks: how often does a px stand at the least of all planes where the picture is FINE?    python -B control.py      (after least.py)
Cells of 48 px over the whole window. Judged: the own pair agrees at r >= 0.5, light over 5 DN, pair not at the ends. Fine: alike (r of the fold's fine band with plane A,
noise of A taken off) >= 0.95 and kept 0.85 to 1.15. Lost: kept under 0.6."""
import numpy as np
import own
for n in ('cy-w0', 'cy-w1', 'be-w0', 'beF', 'cx-w0', 'cx-w1', 'cx-w2'):
    z = np.load(own.OUT + 'out/least-%s.npz' % n)
    g = lambda k: z['cell_' + k]      # noqa: E731
    l, k, a = g('least')[1], (g('ka') + g('kb')) / 2, np.minimum(g('aa'), g('ab'))
    ok = (g('r') >= .5) & (g('light') > 5) & (g('pair') > 0) & (g('pair') < g('pair').max() - 1)
    fine, lost = ok & (a >= .95) & (k > .85) & (k < 1.15), ok & (k < .6)
    dark = g('light') <= 5
    q = lambda m: ' '.join('%.2f' % v for v in np.percentile(l[m], (10, 50, 90))) if m.sum() else '-'      # noqa: E731
    print('%s cells %d judged %d, ground %d (at the least %s) | fine %d: at the least, 10 50 90 %%: %s, share of them half or more at the least %.2f | lost %d: %s, half or more %.2f, under a tenth %.2f'
          % (n, l.size, ok.sum(), dark.sum(), q(dark), fine.sum(), q(fine), (l[fine] >= .5).mean(), lost.sum(), q(lost), (l[lost] >= .5).mean() if lost.sum() else 0, (l[lost] < .1).mean() if lost.sum() else 0))
    for lo, hi in ((0, .02), (.02, .1), (.1, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01)):
        m = ok & (l >= lo) & (l < hi)
        if m.sum() > 4:
            print('    at the least %.2f to %.2f: %4d cells, kept median %.2f (10 %% %.2f), alike %.2f' % (lo, hi, m.sum(), np.median(k[m]), np.percentile(k[m], 10), np.median(a[m])))
