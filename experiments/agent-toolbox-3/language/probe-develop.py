"""Is today's Develop a program in the calculus? Compares values with strehl-edit's own, in bits.
    python probe-develop.py <session.exe> <master.tiff>"""
import sys, time
import numpy as np
from look import *
import develop as d

s = Session(sys.argv[1])
print(s.open('m', sys.argv[2], levels=7, keep=True))
rect = [int(v) for v in sys.argv[3].split(',')] if len(sys.argv) > 3 else [4000, 3000, 5200, 3900]
SETTINGS = dict(exposure=0.7, contrast=20, highlights=-60, shadows=35, whites=-10, blacks=15, temperature=12, tint=-8, vibrance=50, saturation=10)
for name, k in [('no settings', {}), ('ten settings', SETTINGS)]:
    head, v = s.ask(cmd='develop', name='m', rect=rect, recipe={'version': 1, 'global': k} if k else None)
    v = np.moveaxis(v.reshape(3, head['h'], head['w']), 0, 2)
    limit = head['limit']
    for exact in (True, False):
        mine = s.run(lambda w: d.finish(w, w.light, limit, **k), 'm', rect=rect, exact=exact, fresh=True)
        bits = (mine.view(np.uint32) != v.view(np.uint32)).sum()
        print(f"{name}, exact={exact}: {bits} of {v.size} values differ in bits, greatest gap {np.abs(mine - v).max():.2e}; "
              f"product {head['run_ms']:.1f} ms, session {s.last['run_ms']:.1f} ms, {s.last['steps']} steps, word {s.last['word']}")
print('gamut limit: product', limit, 'measured by a program on 63 tiles', d.gamut_limit(World(s, Graph(), 'm', None, {})))
s.close()
