"""What `lost` keeps between runs, on a real window: is the kept reading the same answer, and does another merge of the window use it? python -B keeps.py three"""
import sys
import time
from base import load, np
from bench import lost
from bench.grid import _Drawn
w, v, _, _ = load(sys.argv[1])
fresh = lambda: load(sys.argv[1])[0]
reads, real = [], _Drawn.read
_Drawn.read = staticmethod(lambda *a, **k: (reads.append(1), real(*a, **k))[1])
out = []
for what, a, most in (('first', v, None), ('again', v, None), ('another merge', np.roll(v, 1, 1), None), ('its own', None, None)):
    t = time.monotonic()
    g = lost(fresh(), at='grid', master=a, most=most)
    print(what, len(g.places), 'places', len(g.cells), 'cells; the planes were read', len(reads), 'times', round(time.monotonic() - t), 's beside other work', flush=True)
    out.append(g)
print('the second is the first:', out[0].cells == out[1].cells and out[0].places == out[1].places)
told = {(p.x, p.y): p for p in out[0].places}
for x, y in ((3396, 2192), (3388, 2524), (3812, 2640), (3176, 1508)):
    print(x, y, 'cut', repr(told[x, y].cut) if (x, y) in told else 'not named')
print('of the first twenty named by itself, called cut:', sum(bool(p.cut) for p in lost(fresh(), at='grid', master=v).places))
