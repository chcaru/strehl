"""stack.py <subject>: luma and variance of every plane, and each plane's cell weights, kept on G:"""
from gl import *
n = sys.argv[1]; w = W(n); K = len(w.fr); L = np.lib.format.open_memmap(ME/f'stack/{n}-l.npy', 'w+', F, (K, w.h, w.w)); V = np.lib.format.open_memmap(ME/f'stack/{n}-v.npy', 'w+', F, (K, w.h, w.w)); Z = []
for k in range(K):
    room(); a = w.read(k, (1, 2, 12)); l = .5*(a[0]+a[1]); L[k] = l; V[k] = a[2]; e = cells((l-blur(l, 1.))**2); Z.append(np.maximum(three(e)-1.25*KV*three(cells(a[2])), 0)/1024)
np.save(ME/f'stack/{n}-z.npy', np.array(Z)); print(n, K, w.h, w.w)
