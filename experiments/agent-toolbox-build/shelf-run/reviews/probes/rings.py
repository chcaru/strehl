"""Round rings on a made skin: how many of 40 does square-count call square? And which letters does the default typeface lack?

    python rings.py SIGNED        a copy where the tools are signed
"""
import importlib, os, sys
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
import numpy as np
sys.path.insert(0, sys.argv[1] + '/scripts'); importlib.import_module('bench'); S = importlib.import_module('bench.shelf'); sq = S.use('square-count', quiet=True)
rng = np.random.default_rng(1)
for r in (4, 5, 6, 7, 8):
    for soft in (0, .7):
        n = 0
        for k in range(40):
            im = np.full((160, 160, 3), .08, np.float32)*np.float32([.8, 1, .9])*(1+rng.normal(0, .03, (160, 160, 3))).astype(np.float32); y, x = np.mgrid[:160, :160]; cy, cx = 80+rng.uniform(-.5, .5, 2)
            d = np.hypot(y-cy, x-cx); im += (6*np.exp(-d**2/9.7))[..., None].astype(np.float32); line = np.clip(1.1-abs(d-r), 0, 1) if soft else (abs(d-r) < .6).astype(float)
            im[..., 0] = np.where(d < r-.6, im[..., 0]*.2, im[..., 0]); im[..., 0] = im[..., 0]*(1-line)+line*(np.minimum(im.max(2), 1)+.9)
            n += sq(im)['squares'] > 0
        print(f'round ring of {r} px, {"soft" if soft else "hard"} line: {n} of 40 counted as a square')
from PIL import ImageFont, __version__
f = ImageFont.load_default(24); m = lambda c: (f.getmask(c).size, bytes(f.getmask(c)))
box = m('\uffff'); print(__version__, f.getname(), {n: m(c) == box for n, c in (('micro sign', '\xb5'), ('greek mu', '\u03bc'), ('u', 'u'), ('male', '\u2642'), ('e acute', '\xe9'), ('degree', '\xb0'))}, '(True: the empty box)')
