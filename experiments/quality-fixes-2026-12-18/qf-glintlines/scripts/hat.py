"""hat.py <subject>: the most any single plane shows of a thin lit thing: white top-hat (5 x 5 and 7 x 7), over 5 sigma, by its share of the level"""
from gl import *
n = sys.argv[1]; L = np.load(ME/f'stack/{n}-l.npy', mmap_mode='r'); V = np.load(ME/f'stack/{n}-v.npy', mmap_mode='r'); TH = (0., .3, .4, .5, .6, .7); out = {}
for r in (2, 3):
    se = np.ones((2*r+1,)*2, np.uint8); mx = [np.zeros(L.shape[1:], F) for _ in TH]; ka = [np.zeros(L.shape[1:], np.uint8) for _ in TH]
    for k in range(len(L)):
        room(); x = np.array(L[k]); th = x-cv2.morphologyEx(x, cv2.MORPH_OPEN, se, borderType=cv2.BORDER_REPLICATE); g = np.maximum(th-5*np.sqrt(np.maximum(V[k], 0)), 0); rel = th/np.maximum(x, 1e-3)
        for m, a, t in zip(mx, ka, TH): q = np.where(rel >= t, g, 0); up = q > m; m[up] = q[up]; a[up] = k
    for m, a, t in zip(mx, ka, TH): out[f'm{r}_{int(10*t)}'] = m; out[f'k{r}_{int(10*t)}'] = a
np.savez(ME/f'stack/{n}-hat.npz', **out); print(n)
