"""The places with 12 squares or more that the breadth rule leaves unnamed: what stands there? A crop of the merge, and the figures of the squares."""
from rev import *
import bench, cv2
from bench import arms, price
N = sys.modules['bench.nets']; P = sys.modules['bench.price']
for n, spots in (('scarab-3', [('whole', 4260, 2404), ('today', 3740, 1724)]), ('scarab-1', [('today', 4484, 4696), ('today', 4524, 4696)])):
    w = opened(n).wide; more = dict(filled_by=w.build, camera=None if w.about.get('noise') else 'ILCE-7CR:100')
    a = arms(w, {'today': {}, 'whole': {'STREHL_SITE_LIFT_DETAIL': 'whole'}}, **more); near = P._near(w, 40)
    x0, y0 = w.where(0, 0)
    for name, x, y in spots:
        v = near.held.net(a[name].light); i, j = y - y0, x - x0
        c = v[(i - 20) // 2:(i + 20) // 2, (j - 20) // 2:(j + 20) // 2]
        print('=====', n, name, x, y, 'squares', int((c > 1).sum()), 'most', round(float(c.max()), 1), '%'); print('\n'.join(''.join('#' if q > 1 else '.' for q in row) for row in c))
        k = np.unravel_index(c.argmax(), c.shape); r, s = i - 20 + 2 * k[0], j - 20 + 2 * k[1]
        print('green of 12 x 12 px round the worst square'); print(np.asarray(a[name].light[r - 5:r + 7, s - 5:s + 7, 1]).round().astype(int))
        q = np.concatenate([np.asarray(a[m].light[i - 30:i + 30, j - 30:j + 30]) for m in ('today', 'whole')], 1); q = np.clip(q / np.quantile(q, .99), 0, 1) ** .45
        cv2.imwrite(str(ME / 'out' / f'line-{n}-{name}-{x}.png'), cv2.resize((255 * q[..., ::-1]).astype('u1'), None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST))
