"""Light beside the flakes (camera green x1000, medians) by distance from the outline of line.py, 0 to 60 px, on the raws and the masters: python halo.py master..."""
import sys, pathlib, numpy as np
import line as L, rawpic
b = (0, 1, 2, 3, 4, 6, 8, 11, 15, 20, 30, 45, 70)
it = [('0.6 s raws', rawpic.gather('flakes', 'short', 74, L.X, L.Y, L.W, L.H)[0][..., 1] * 9.94), ('6 s raws', rawpic.gather('flakes', 'base', 74, L.X, L.Y, L.W, L.H)[0][..., 1])] + [(pathlib.Path(f).parent.name, L.cam(f)[..., 1]) for f in sys.argv[1:]]
print('%-11s' % 'px out', *('%6s' % ('<%d' % q) for q in b[1:]))
for n, G in it: print('%-11s' % n, *('%6.1f' % (1000 * np.median(G[(L.d > p) & (L.d <= q)])) for p, q in zip(b, b[1:])), ' mean', *('%6.1f' % (1000 * np.mean(G[(L.d > p) & (L.d <= q)])) for p, q in zip(b, b[1:])))
