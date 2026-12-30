"""Are the shots of the five things, and of the owner's six sheets, sharp at their places: the figure of fine detail that a later deck uses, and the finest detail of section 12.   python -B softness.py

For the box with 6 px round it, with 24 px round it, and the square of 120 px: each shown plane over the window's best, and which plane is best. No answer of any reader is read."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import contextlib
import io
import cv2
import numpy as np
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-lines-E-read\scripts')
import bench
G = 'G:/strehl-work/'
# x, y, width, height of the finished file; the planes shown
THINGS = {'blocks (sheet 1)': ('one', 4053, 4792, 21, 15, (143, 144)), 'ribs (sheet 2)': ('one', 4101, 4582, 15, 16, (141, 142)), 'streak': ('two', 2005, 2214, 42, 13, (61, 82)),
          'spot': ('one', 4472, 4387, 8, 8, (129, 130)), 'thread': ('one', 4571, 4635, 20, 21, (124, 125)), 'sheet 3': ('two', 2217, 2985, 26, 26, (124, 125)),
          'sheet 4': ('two', 2198, 3063, 26, 26, (124, 125)), 'sheet 5': ('two', 2304, 2371, 26, 26, (112, 113)), 'sheet 6': ('one', 4392, 4179, 26, 26, (130, 131))}
alpha = np.load(G + 'qf-mends/store/through/green-scarab-a2-af04061c57ee-8ccb7fcf3872d7/alpha.npy', mmap_mode='r')
_finest, root = (getattr(sys.modules['bench.sharpest'], k) for k in ('_finest', 'root'))
for name, folder in (('one', 'scarab'), ('two', '300be2a2eb35247acef07706')):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        w = bench.window(G + 'tb3-window/store3/' + folder).wide
    x0, y0 = w.where(0, 0)
    some = {k: v for k, v in THINGS.items() if v[0] == name}
    has = {k: np.zeros((3, 2, len(w.numbers))) for k in some}
    lit = {k: np.zeros(len(w.numbers)) for k in some}
    for n in range(len(w.numbers)):
        green = w.planes[n][..., 1]
        for k, (_, x, y, a, b, _) in some.items():
            i, j = y + 181 - y0, x - 44 - x0
            for q, r in enumerate((6, 24, None)):
                t, l, h, wide = (i - r, j - r, b + 2 * r, a + 2 * r) if r is not None else (i + b // 2 - 60, j + a // 2 - 60, 120, 120)
                v = np.array(green[t - 9:t + h + 9, l - 9:l + wide + 9], np.float32)
                on = np.asarray(alpha[t + y0:t + y0 + h, l + x0:l + x0 + wide]) >= 128
                s = np.s_[9:9 + h, 9:9 + wide]
                has[k][q, 0, n] = ((v - cv2.GaussianBlur(v, (0, 0), 1.2))[s][on] ** 2).mean()
                has[k][q, 1, n] = (_finest(np.ascontiguousarray(root(v)))[s][on] ** 2).mean()
                if q == 0:
                    lit[k][n] = v[s][on].max()
    for k, (*_, pair) in some.items():
        print(k, 'shown', pair)
        for q, area in enumerate(('box and 6 px', 'box and 24 px', 'square')):
            for m, word in enumerate(('light less a blur of 1.2', 'finest, in the root')):
                v = has[k][q, m]
                v = np.sqrt(np.maximum(v - np.quantile(v, .05), 0))             # the least planes stand for noise
                near = v[max(pair[0] - 6, 0):pair[1] + 7].max()
                order = [int(p) for p in np.argsort(-v)[:6]]
                print('   ', area, '|', word, '|', [round(float(v[w.numbers.index(p)] / v.max()), 2) for p in pair], '| best', [w.numbers[p] for p in order], '| over the best within 6 planes of the pair', [round(float(v[w.numbers.index(p)] / near), 2) for p in pair])
        print('    brightest px of the box: pair', [round(float(lit[k][w.numbers.index(p)])) for p in pair], 'median plane', round(float(np.median(lit[k]))), 'at the best plane by the box', round(float(lit[k][has[k][0, 0].argmax()])))
