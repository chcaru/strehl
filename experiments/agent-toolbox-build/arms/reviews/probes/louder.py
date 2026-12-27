"""The page: 'with the finest size drawn 1.3 times as strongly today's 725 squares became 1,346'. The count of the shipped call."""
from rev import *
import bench
from bench import arms, price
P = sys.modules['bench.price']; w = opened('scarab-1').wide; more = dict(filled_by=w.build, camera='ILCE-7CR:100')
a = arms(w, {'today': {}}, **more)['today'].light
v = np.stack([a[..., q] + .3 * P._finest(a[..., q]) for q in range(3)], -1).astype('f4')
p = price(w, a, v); print(p.net['before'], p.net['after'], p.net['left'], p.worst.get('more net'))
