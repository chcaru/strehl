"""Is `whole` in this master? Asked directly, beside check C of gate.py, which cannot tell on finished light: python -B nearer.py <new master.tiff>
For a look; no gate. Fixed before it was run. Where the window's finished folds with `on` alone and with `whole` part by over 0.002 of the light in a colour: how far does the
master lie on the way from the one (0) to the other (1)? The middle of all such values, and the share that lies nearer to `whole`. Asked of the cure's master too."""
from base import *

for n in ('scarab-3', 'scarab-2', 'scarab-1'):
    w = arms.place(n, 256); x0, y0 = w.where(0, 0); h, wd = w.shape; c = np.s_[256:-256, 256:-256]; o, b = (np.load(G / 'out' / f'{a}2-{n}.npy', mmap_mode='r')[c] for a in ('on', 'both')); d = b - o; s = np.abs(d) > .002
    for what, f in (('the new master', sys.argv[1]), ('the cure', MASTER['cure'])):
        t = (strip(f, y0 + 256, x0 + 256, h - 512, wd - 512)[s] - o[s]) / d[s]; print(f'{n} {what:<15} {int(s.sum())} values: the middle {np.median(t):+.3f}, a quarter under {np.quantile(t, .25):+.3f}, a quarter over {np.quantile(t, .75):+.3f}; nearer to `whole` {np.mean(t > .5):.1%}', flush=True)
