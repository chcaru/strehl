"""The device's own rule against the review's replay of the rule, before the restoration.   python -B against-review.py <dump root> <tag> ...

The dump build writes every device finish whole; the last one is the picture. The review kept its replay of the same rule (`slots`, and `exact`, which keeps every plane apart) for its rectangles.
Green, DN, from 192 level-0 px inside each rectangle, the same place where the review compared its default with its own device dump, so its line for the default is the yardstick.
Also given: how far the rule moves the picture there at all, so a difference can be weighed.
"""
import pathlib
import sys

import numpy as np

OUT = pathlib.Path('C:/strehl-scratch/impl/qf-review-haze/b/out')
RECTS = {'dfly': [(2688, 256, 1408, 1408), (3712, 256, 1040, 1024), (896, 896, 896, 896)], 'ggs': [(1920, 896, 896, 896), (2176, 1920, 896, 896)],
         'gs': [(1664, 1536, 896, 1280), (1024, 1920, 768, 768)]}
C, W, H = 192, 4752, 3168


def green(a):
    return .5 * (a[1].astype(np.float64) + a[2])


for tag in sys.argv[2:]:
    f = sorted(pathlib.Path(sys.argv[1], tag).glob('finish?-%dx%d.f32' % (W, H)))[-1]
    d = np.memmap(f, np.float32, 'r', shape=(12, H, W))
    for r, (x, y, w, h) in enumerate(RECTS[tag]):
        cut = np.s_[C:h - C, C:w - C]
        g = green(np.array(d[:, y:y + h, x:x + w]))[cut]
        s, e, o = (green(np.load(OUT / ('%s%d-%s.npy' % (tag, r, k))))[cut] for k in ('slots', 'exact', 'default'))
        for n, q in (('slots', s), ('exact', e)):
            k = np.abs(g - q)
            i, j = np.unravel_index(k.argmax(), k.shape)
            print('%s r%d %s, rule on the device against the replay: median %.4f DN, 99 %% %.3f, most %.1f DN at picture %d,%d (device %.0f, replay %.0f, default %.0f); over 1 DN and 1 %%: %.4f %% of the px' % (
                tag, r, f.name[:7], np.median(k), np.percentile(k, 99), k.max(), 2 * (x + C + j), 2 * (y + C + i), g[i, j], q[i, j], o[i, j], 100 * ((k > 1) & (k > .01 * np.abs(q))).mean()) + (' [%s]' % n))
        k = np.abs(g - o)
        print('     the rule against the default there: median %.3f DN, 99 %% %.1f, most %.0f DN' % (np.median(k), np.percentile(k, 99), k.max()))
