"""Where the parked rim fix changes the beetle's master: whole frames, so under the lock."""
import numpy as np
import tifffile
from scipy import ndimage as ndi

M = {k: tifffile.memmap('runs/jav-%s/master.tiff' % k, mode='r') for k in ('off', 'rank', 'rim', 'rimrank')}


def diff(a, b):
    n, most, d16 = 0, 0.0, np.zeros(M[a].shape[:2], np.float32)
    for y in range(0, d16.shape[0], 256):
        p, q = np.asarray(M[a][y:y + 256]), np.asarray(M[b][y:y + 256])
        d = np.abs(p - q).max(2)
        d16[y:y + 256] = d
        n += int((d > 0).sum())
    for limit in (0.05, 0.3):
        mask = d16 > limit
        lab, k = ndi.label(ndi.binary_dilation(mask, iterations=6))
        print(a, 'to', b, 'px changed at all %d; over %g master units: %d px in %d places; largest %.3f' % (n, limit, mask.sum(), k, d16.max()))
        size = np.bincount(lab.ravel(), mask.ravel().astype(float))
        for i in np.argsort(-size[1:])[:14] + 1:
            if i < len(size):
                yy, xx = np.nonzero((lab == i) & mask)
                print('  (%d, %d) %d px, largest %.2f' % (xx.mean(), yy.mean(), len(xx), d16[yy, xx].max()), end=';')
        print()


diff('off', 'rim')
diff('rank', 'rimrank')
