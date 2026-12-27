"""How often the planes are read, against what the pages say of it. On a real kept window; planes counted at the file."""
from rev import *
import bench, collections
from bench import arms, drawing, price, sheet
J = sys.modules['bench.judge']; count = [0]
real, green = bench.Window._read, J._green
bench.Window._read = lambda self, k, *a, **b: (count.__setitem__(0, count[0] + 1), real(self, k, *a, **b))[1]
def g(w, k): count[0] += 1; return green(w, k)
J._green = g
def say(what, f):
    count[0] = 0; r = f(); print(f'{what:<60} {count[0] / 182:.2f} readings of all planes', flush=True); return r
more = lambda w: dict(filled_by=w.build, camera='ILCE-7CR:100')
w = opened('scarab-1'); a = arms(w, {'today': {}, 'whole': {'STREHL_SITE_LIFT_DETAIL': 'whole'}}, **more(w))
say('sheet, sharp', lambda: sheet(str(ME / 'out' / 'reads1.png'), {'one shot': 'sharp'} | dict(a), [('One', (4600, 4700))], w=w))
say('sheet, sharp in the dark', lambda: sheet(str(ME / 'out' / 'reads2.png'), {'one shot': 'sharp in the dark'} | dict(a), [('One', (4600, 4700))], w=w))
say('drawing by sizes, first', lambda: drawing(w, a)); say('drawing by sizes, again', lambda: drawing(w, a))
say('price after drawing by sizes', lambda: price(w, a['today'], a)); say('price again', lambda: price(w, a['today'], a))
w = opened('scarab-1'); say('drawing, the map, first', lambda: drawing(w, a['today'])); say('price after the map', lambda: price(w, a['today'], a))
w = opened('scarab-1'); print(say('price, nothing asked before', lambda: price(w, a['today'], a)))
