"""Point 4, the net's row: the count of `price` against its page (over 1 % of the light), and what is found of planted nets by the SHIPPED code."""
from rev import *
import bench
from bench import arms, price
P, N = sys.modules['bench.price'], sys.modules['bench.nets']
print('price.OVER', P.OVER, 'nets.OVER', N.OVER)
for n in sys.argv[1:]:
    w = opened(n).wide; more = dict(filled_by=w.build, camera=None if w.about.get('noise') else 'ILCE-7CR:100')
    a = arms(w, {'today': {}, 'whole': {'STREHL_SITE_LIFT_DETAIL': 'whole'}}, **more)
    p = price(w, a['today'], a['whole']); print('=====', n); print(p)
    held = p._w._measured['near', 40].held; d = p._w._measured['drawn', 40]
    ny, nx = d.inside.shape; ins = d.inside.repeat(20, 0).repeat(20, 1)
    for name in a:
        v = held.net(a[name].light); m = np.zeros(v.shape, bool); m[:ins.shape[0], :ins.shape[1]] = ins
        print(name, 'squares inside over 1, 1.25 %:', [(int((v[m] > t).sum())) for t in (1, 1.25)], 'whole place:', [(int((v > t).sum())) for t in (1, 1.25)])
    x0, y0 = w.where(0, 0); places = [(g['y'] - y0, g['x'] - x0) for g in p.glints]
    for plant in (1, 2, 4, 8):
        out = []
        for sure in (1., 3.):
            for over in (1., 1.25):
                N.PLANT, N.SURE, N.OVER = float(plant), sure, over; out.append(f'{sure:g} noise, over {over:g} %: {held.found(a["today"].light, places):.3f}')
        print('planted', plant, '%', '; '.join(out))
    N.PLANT, N.SURE, N.OVER = 4., 1., 1.
