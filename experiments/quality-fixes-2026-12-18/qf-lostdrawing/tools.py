"""The toolbox asked as a stranger would, at the wing: lost, texture, why, by_size.   python -B tools.py"""
from common import *

w = opened('dragonfly')
X, Y, a, b = w._rect
w._place = [X + 1024, Y + 512, 2304, 1024]                                      # a smaller place round the wing; what is folded is all that was kept


def ask(name, f):
    try:
        print('=== ' + name, flush=True)
        print(f(), flush=True)
    except Exception as why:
        print('REFUSED or failed:', type(why).__name__, str(why)[:700], flush=True)


print('place', w.where(0, 0), w.shape)
ask('lost, 200 px', lambda: bench.lost(w, WING, shots=False))
ask('lost, 40 px', lambda: bench.lost(w, WING, size=40, shots=False))
with held('the bench at the wing'):
    R.THREADS = 6
    ask('by_size as it comes', lambda: bench.by_size(w, WING, 32, plane=102, filled_by=w.build))
    R.THREADS = 2
    ask('by_size, two threads', lambda: bench.by_size(w, WING, 32, plane=102, filled_by=w.build))
    R._last.clear()
    ask('why', lambda: bench.why(w, *WING, filled_by=w.build))
