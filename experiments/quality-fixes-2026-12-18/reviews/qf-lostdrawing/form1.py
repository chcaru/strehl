"""E, last step: the form on the first read whose haze begins at size 1, and what it changes.   python -B form1.py   -> out/beetle/form1.npy (upright, the folds' own px)
Order of the checks: the replay's first read against the lane's engine fold haze-from-1; then the form against engine two-reads at the two veils, and the whole window's extent."""
from lib import *
sys.path.insert(0, 'G:/strehl-work/qf-review-pitfit/py'); import last6 as l; from orient import upright
n = 'beetle'; s = l.St(n); x, m, _ = l.make(s, noise=(1.334 ** 2, .404)); cut = lambda a: np.ascontiguousarray(a[OFF:-OFF, OFF:-OFF])
f1, first = cut(upright(0, x)).astype('f4'), cut(upright(0, s.today)).astype('f4'); np.save(OUT / n / 'form1.npy', f1); e = np.asarray(arm(n, 'haze from 1')); I = np.s_[150:-150, 150:-150]
d = np.abs(first - e)[I]; b = np.abs(np.asarray(arm(n, 'haze')) - e)[I]; print('first read against the engine\'s haze from 1: 99 %% %.4f DN, farthest %.2f; must differ, engine haze from 2: 99 %% %.3f' % (np.quantile(d, .99), d.max(), np.quantile(b, .99)))
x0, y0, *_ = frame(n); g = lambda a: cv2.GaussianBlur(np.ascontiguousarray(np.asarray(a)[..., 1]), (0, 0), 4.)
A = {k: g(arm(n, k)) for k in ('today', 'haze', 'haze from 1', 'pits')} | {'two reads on size 1': g(f1)}
for X, Y in ((4336, 3152), (4208, 3504), (4385, 3233), (4185, 3513), (4945, 3473), (4345, 3393), (4065, 3633)):
    c = np.s_[Y - y0 - OFF - 20:Y - y0 - OFF + 20, X - x0 - OFF - 20:X - x0 - OFF + 20]; k = [np.median(cv2.GaussianBlur(plane(n, q, (1,))[..., 0][Y - y0 - 40:Y - y0 + 40, X - x0 - 40:X - x0 + 40], (0, 0), 4.)[20:60, 20:60]) for q in range(80, 112)]
    print('%d,%d smooth green, middle of 40 px, DN: ' % (X, Y) + ', '.join('%s %.1f' % (a, np.median(v[c])) for a, v in A.items()) + '; planes 80 to 111 %.1f to %.1f' % (min(k), max(k)))
