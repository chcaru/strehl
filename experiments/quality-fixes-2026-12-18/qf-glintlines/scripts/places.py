"""Line S. places.py <subject> <arm>: every place where the finished picture with the guard differs from the one without by over four noises
(one shot's green noise by the injected model at that light), listed; the twelve largest (summed difference of the roots)."""
from judge import *
def scale(n, a): m, f = arr(n, a+'.merge')[..., 1], arr(n, a)[..., 1]; m, f = np.asarray(m[::7, ::7]), np.asarray(f[::7, ::7]); u = f > np.percentile(f, 50); return float(np.median(m[u]/f[u]))
def model(n):
    L, V = (np.load(ME/f'stack/{n}-{q}.npy', mmap_mode='r') for q in 'lv'); k = len(L)//2; x, v = np.asarray(L[k][::9, ::9]).ravel(), np.asarray(V[k][::9, ::9]).ravel(); u = v < np.percentile(v, 90); b, a = np.polyfit(x[u], v[u], 1); return a, b
def places(n, a):
    p, q = (np.asarray(arr(n, x)[..., 1], np.float64) for x in (a, a+'+guard')); s = scale(n, a); v0, v1 = model(n); sd = np.sqrt(np.maximum(v0+v1*np.maximum(p, 0)*s, .1)*2)  # green of a pixel, not the mean of two
    d = (q-p)*s/sd; lab, k = nd.label(nd.binary_dilation(np.abs(d) > 4, iterations=3)); X, Y = org(n); r = lambda v: np.sqrt(np.maximum(v, 0)*s); w = np.abs(r(q)-r(p))*(np.abs(d) > 4); ids = np.arange(1, k+1)
    size = nd.sum(w, lab, ids); cnt = nd.sum(np.abs(d) > 4, lab, ids); mid = nd.center_of_mass(w+1e-12, lab, ids); most = nd.maximum(np.abs(d), lab, ids); o = np.argsort(-size)
    return [dict(x=int(round(mid[i][1]))+X, y=int(round(mid[i][0]))+Y, pixels=int(cnt[i]), noises=round(float(most[i]), 1), size=round(float(size[i]), 1)) for i in o], float((np.abs(d) > 4).mean())
if __name__ == '__main__':
    n, a = sys.argv[1:]; L, f = places(n, a); (ME/f'work/places-{n}-{a}.json').write_text(json.dumps(L)); print(n, a, len(L), 'places,', '%.3f %% of the pixels' % (100*f), *(f"{q['x']},{q['y']}:{q['pixels']}px" for q in L[:12]))
