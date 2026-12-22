"""The violet dots at the rim: python violet.py master...  In 60 x 60 px round (2050, 1145): px whose master red and blue are both over 1.5 x green and over 0.01,
their count and light (sum of red + blue - 2 green), and the lowest green."""
import sys, pathlib, numpy as np, tifffile
for f in sys.argv[1:]:
    q = np.asarray(tifffile.memmap(f, mode='r')[1115:1175, 2020:2080]).astype(float); r, g, b = q[..., 0], q[..., 1], q[..., 2]; g0 = np.maximum(g, 1e-4); m = (r > 1.5 * g0) & (b > 1.5 * g0) & (r > .01) & (b > .01)
    print('%-12s violet px %4d, excess %.3f, lowest green %.4f, px under 0 green %d' % (pathlib.Path(f).parent.name, m.sum(), (r + b - 2 * g)[m].sum(), g.min(), (g <= 0).sum()))
