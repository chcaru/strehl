"""How far the lane's replay stands from the engine, tails and places, not the median.    python -B replay.py      light
Green, picture px, 64 px of the border left out as the lane did, and then the inner part that its grid used (80 px)."""
import numpy as np
import own
from scipy.ndimage import uniform_filter
S = 'G:/strehl-work/qf-pitfloor/stage/'
P = {'cy': {'P1': (3970, 3936), 'P2': (3976, 4053), 'P3': (3961, 3783), 'F1': (3130, 6575), 'F2': (4096, 4180), 'F3': (3616, 3596)},
     'be': {'P1': (4950, 3580), 'P2': (4587, 3810), 'F1': (3800, 3130), 'F2': (2080, 2850), 'F3': (2505, 2850), 'F4': (2980, 3230)}}
for tag, name in (('cyA', 'cy/w0'), ('cyB', 'cy/w1'), ('beP', 'be/w0'), ('beF', 'beF'), ('cyA haze', 'cyR/w0')):
    W = own.opened(name)
    e = own.pic(W.fold)
    r = np.load(S + 'cells-%s.npz' % tag.split()[0])['rule cf' if 'haze' in tag else 'today']
    d = np.abs(r - e)
    m = np.zeros(d.shape, bool)
    m[80:-80, 80:-80] = True
    q = np.percentile(d[m], (50, 90, 99, 99.9))
    rel = d / np.maximum(e, 5)
    y, x = np.unravel_index(np.where(m, d, 0).argmax(), d.shape)
    print('%-8s DN: median %.3f, 90 %% %.2f, 99 %% %.1f, 99.9 %% %.1f, worst %.0f at upright %s where the engine has %.0f | over 5 %% of the light: %.3f of px, over 20 %%: %.4f' % (
        tag, *q, d[m].max(), W.up(y, x), e[y, x], (rel[m] > .05).mean(), (rel[m] > .2).mean()))
    b = uniform_filter((rel > .05).astype(np.float32), 64)[80:-80:64, 80:-80:64]
    print('      64 px cells with over a tenth of the px off by over 5 %%: %.3f; rows that hold them (upright x): %s' % ((b > .1).mean(), np.unique(np.nonzero(b > .1)[0] * 64 + 80 + W.y).tolist()[:30]))
    for k, (ux, uy) in P[tag[:2]].items():
        r0, c0 = W.at(ux, uy)
        if 40 < r0 < W.h - 40 and 40 < c0 < W.w - 40:
            s = np.s_[r0 - 24:r0 + 24, c0 - 24:c0 + 24]
            print('      %s: median off %.3f, worst %.2f DN, of %.0f; share off by over 5 %% %.3f' % (k, np.median(d[s]), d[s].max(), np.median(e[s]), (rel[s] > .05).mean()))
