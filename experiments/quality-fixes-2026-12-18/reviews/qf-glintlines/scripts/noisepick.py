"""Point A: can noise win the guard's pick? The guard's own arithmetic, written again from its text, on pure noise: flat ground of a level, K shots, the
injected model's variance (gain and read noise fitted to the dragonfly's kept noise of the luma). Then whether the merge (their mean) ever vouches with it."""
from w import *; from scipy import ndimage as nd
rng = np.random.default_rng(5); K = 151; n = 256
thin = lambda y: y-nd.maximum_filter(nd.minimum_filter(y, 5, mode='nearest'), 5, mode='nearest')
def strength(y, v): t = thin(y); return np.where((t > 0) & (t >= .5*y), np.maximum(t-25*v/np.maximum(t, 1e-9), 0), 0)
d = WIN['dragonfly']; h = head(d); print('noise by colour in the list:', h.get('noise'))
for read, gain in ((1.0, .2), (2.0, .2)):
    for level in (0., 1., 3., 10., 30., 100., 1000., 30000.):
        best = np.zeros((n, n), np.float32); light = best.copy(); sm = np.zeros((n, n))
        for k in range(K):
            y = level+np.sqrt(read**2+gain*level)*rng.standard_normal((n, n)); v = np.full((n, n), read**2+gain*level); s = strength(y, v); u = s > best; best[u] = s[u]; light[u] = y[u]; sm += y
        for tag, eff in (('mean of all', K), ('mean of 4', 4)):
            m = sm/K if eff == K else level+np.sqrt((read**2+gain*level)/4)*rng.standard_normal((n, n)); held = thin(m); t = np.minimum(held, best); off = np.abs(m-light)/np.maximum(light, 1e-9); line = np.where((t > 0) & (light > 0), np.clip((t-0)/(.2*np.maximum(t, 1e-9)), 0, 1)*np.clip(2-off/.12, 0, 1), 0)
            print(f'read {read} level {level:7.0f} DN: noise wins the pick at {100*(best > 0).mean():6.3f} % of sites; with a merge that is the {tag}: vouched at {100*(line > 0).mean():.4f} %, the layer taken as showing nothing')
