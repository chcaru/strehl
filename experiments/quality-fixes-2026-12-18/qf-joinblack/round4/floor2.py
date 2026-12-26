"""The same in the engine's own merge of today (whole.f32): the share of green photosites that hold exactly the least, or the greatest, light of all planes.
    python -B floor2.py"""
from sim import *
for name in ('dragonfly', 'beetle', 'scarab'):
    h = head(name)
    _, _, W, H = h['rect']
    w = np.array(np.memmap(KEPT / name / 'whole.f32', '<f4', 'r', shape=(12, H, W))[1])
    lo = hi = None
    best = np.zeros((H, W), 'f4')
    for q, _, (v,) in planes(name, (1,)):
        lo, hi = (v, v) if lo is None else (np.minimum(lo, v), np.maximum(hi, v))
        g = np.sqrt(np.maximum(v, 0) + 25)
        best = np.maximum(best, cv2.blur(np.abs(g - cv2.blur(g, (5, 5))), (9, 9)))
    s = np.s_[150:-150, 150:-150]
    low, high = (w == lo)[s], (w == hi)[s]
    lit = (np.median(w) * .5 < w)[s]
    print('%s: at the least light of all planes %.3f of the green sites, at the greatest %.3f' % (name, low.mean(), high.mean()), '; by the fine structure of the sharpest plane, quarters from least to most:',
          ['%.2f' % low[(best[s] >= a) & (best[s] <= b)].mean() for a, b in zip(np.percentile(best[s], [0, 25, 50, 75]), np.percentile(best[s], [25, 50, 75, 100]))])
    if name == 'dragonfly':
        for x, y, r in ((2960, 3570, 20), (1844, 5569, 4), (2727, 2656, 4), (2745, 2831, 4), (1820, 5552, 4), (3155, 4707, 4)):
            i, j = where(h, x, y)
            c = np.s_[i - r:i + r, j - r:j + r]
            print('   %d,%d: at the least %.2f; the merge there has %.0f DN in the middle, the least of the planes %.0f' % (x, y, (w == lo)[c].mean(), np.median(w[c]), np.median(lo[c])))
