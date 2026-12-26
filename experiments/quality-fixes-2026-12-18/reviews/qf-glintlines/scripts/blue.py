"""Why the guard is silent at a place: python blue.py WINDOW x y : the guard's terms per plane px, from the kept shots and the kept merge; the layer's own green is not kept: when a witness is there and the merge holds its light, MORE (the layer shows it too) is what stops the guard."""
import sys; from w import *; from witness_f import thin
n, x, y = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); d = WIN[n]; h = head(d); X, Y = corner(d); i, j = (y-Y)//2, (x-X)//2; c = np.s_[i-16:i+17, j-16:j+17]; best = np.zeros((33, 33)); light = best.copy(); who = best.astype(int); top = best.copy()
for k in range(len(h['frames'])):
    p = plane(d, h, k); v = up(.5*(p[1]+p[2]))[c]; t = thin(v); s = np.where((t > 0) & (t >= .5*v), t, 0); u = s > best; best[u] = s[u]; light[u] = v[u]; who[u] = k; u = t > top; top[u] = t[u]
pl = lambda a: np.load(G/f'cols/{n}/{a}.npy', mmap_mode='r')[2*i-32:2*i+34, 2*j-32:2*j+34]
gr = lambda a: pl(a)[..., 1].reshape(33, 2, 33, 2).mean((1, 3))*14848
from scipy import ndimage as nd
w_, H_ = h['rect'][2:]; raw = np.memmap(pathlib.Path(d)/'whole.f32', '<f4', 'r').reshape(-1, H_, w_); m = up(np.array(.5*(raw[1]+raw[2])))[c]; m = m*(np.median(light)/np.median(m) if np.median(m) < 2 else 1); hold = np.clip(2-np.abs(m-light)/np.maximum(light, 1e-9)/.12, 0, 1); l = m; held, drawn = thin(m), nd.maximum_filter(thin(l), 5); t = np.minimum(held, best); more = np.clip((t-drawn)/(.2*np.maximum(t, 1e-9)), 0, 1); hold = np.clip(2-np.abs(m-light)/np.maximum(light, 1e-9)/.12, 0, 1)
diff = np.abs(np.sqrt(np.maximum(pl('layer-off'), 0))-np.sqrt(np.maximum(pl('today'), 0))).max(2).reshape(33, 2, 33, 2).max((1, 3)); on = (diff > np.percentile(diff, 93)) & (np.hypot(*np.mgrid[-16:17, -16:17]) < 13)
print(n, x, y, 'plane px where today differs most', on.sum()); q = lambda a: [round(float(b), 2) for b in np.percentile(a[on], (25, 50, 75))]
for nm, a in (('merge green', m), ('shot light', light), ('strength', best), ('thin without the half-light test', top), ('held', held), ('HOLDS term', hold)): print(f'  {nm:34s}', q(a))
print('   no witness', round(float((best[on] == 0).mean()), 2), 'HOLDS is 0', round(float((hold[on] == 0).mean()), 2), 'channels of merge/today', [[round(float(v), 4) for v in np.median(pl(a).reshape(33, 2, 33, 2, 3).mean((1, 3))[on], 0)] for a in ('layer-off', 'today')])
