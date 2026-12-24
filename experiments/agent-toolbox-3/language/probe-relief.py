"""Is Relief a program in the calculus? Both run on a small real picture (every eighth place of a master).
    python probe-relief.py <session.exe> <master.tiff> <scratch folder>"""
import sys
import numpy as np, tifffile
from look import *
import develop as d

src = tifffile.TiffFile(sys.argv[2]).pages[0]
text = src.description
a = src.asarray()[::8, ::8].copy()
path = sys.argv[3] + '/small.tiff'
tifffile.imwrite(path, a, photometric='rgb', description='\n'.join(l for l in text.splitlines() if not l.startswith('BakedSource')), metadata=None)
s = Session(sys.argv[1])
h, w = a.shape[:2]
print(s.open('m', path, levels=1, keep=True), a.shape)
n = int(np.log2(min(w, h))) - 1
rect = [0, 0, w, h]
k = dict(contrast=20, vibrance=50, saturation=10)
head, v = s.ask(cmd='develop', name='m', rect=rect, recipe={'version': 1, 'global': k}, relief=1.0)
v = np.moveaxis(v.reshape(3, h, w), 0, 2)
_, off = s.ask(cmd='develop', name='m', rect=rect, recipe={'version': 1, 'global': k})
off = np.moveaxis(off.reshape(3, h, w), 0, 2)
r = head['relief']; print(r)
pin = dict(pivot=r['pivot'], exposure=r['exposure'], lo=0.0, hi=1.0)
g = s.run(lambda u: d.relief(u, u.light, head['limit'], 1.0, pin, n)[1], 'm', exact=True)
pin.update(lo=float(g.min()), hi=float(g.max()))
for exact in (True, False):
    mine = s.run(lambda u: d.finish(u, d.relief(u, u.light, head['limit'], 1.0, pin, n, **k)[0], head['limit'], **k), 'm', exact=exact, fresh=True)
    bits = (mine.view(np.uint32) != v.view(np.uint32)).sum()
    print(f"Relief, exact={exact}: {bits} of {v.size} values differ in bits, greatest gap {np.abs(mine - v).max():.2e} (Relief itself moves values by up to {np.abs(off - v).max():.2f}); "
          f"{s.last['steps']} steps, session {s.last['run_ms']:.0f} ms, product {head['relief_s'] * 1e3:.0f} ms")
s.close()
