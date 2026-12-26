"""One more pass over the planes: whose light is it?  python trace.py <subject> <folder>
Writes own2.npy (own plane; where unsure, that of the nearest sure px within 60), least2.npy (as least.npy, for own2),
high.npy (the greatest green of all planes, blurred by 1), and cuts.npz (all planes at the listed places, 128 px)."""
import mat  # first: it sets the thread limits
import json
import sys
import cv2
import numpy as np
from scipy import ndimage as nd

mat.guard()
s, out = sys.argv[1], sys.argv[2]
W = {'beetle': 4, 'scarab': 9, 'dragonfly': 7}[s]
X0, Y0 = mat.corner(s)
own, sure = np.load(out + '/own.npy'), np.load(out + '/sure.npy') > 10
dist, idx = nd.distance_transform_edt(~sure[::4, ::4], return_indices=True)
f = own[::4, ::4][tuple(idx)]
f[dist > 15] = -99
h, w = own.shape
own2 = np.where(sure, own, cv2.resize(f, (w, h), interpolation=cv2.INTER_NEAREST)[:h, :w]).astype('i2')
np.save(out + '/own2.npy', own2)
del own, sure, dist, idx, f
T = json.load(open(out + '/places.json'))
L = [(p['x'], p['y']) for p in T['G'][:24]] + [(p['x'], p['y']) for k in 'LX' for p in [q for q in T[k] if q['step'] >= .5][:14]]
n = mat.count(s)
cuts = np.zeros((len(L), n, 128, 128, 3), 'u2')
M = np.array(mat.MATRIX[s], 'f4').T
TAB = mat.show(np.linspace(0, 1, 8193)).astype('f4')
least = np.full((h, w), 999, 'f4')
high = np.zeros((h, w), 'f4')
for k in range(n):
    p = mat.plane(s, k)
    for i, (x, y) in enumerate(L):
        cuts[i, k] = np.clip(p[y - Y0 - 64:y - Y0 + 64, x - X0 - 64:x - X0 + 64], 0, 65535)
    for t in range(0, h, 512):
        lo, hi = max(t - 24, 0), min(t + 536, h)
        a = np.ascontiguousarray(p[lo:hi]).astype('f4')
        r, q = np.s_[t:min(t + 512, h)], np.s_[t - lo:min(t + 512, h) - lo]
        np.maximum(high[r], cv2.GaussianBlur(a[..., 1], (0, 0), 1)[q], out=high[r])
        m = np.abs(own2[r] - k) <= W
        if m.any():
            b = TAB[(np.clip(a / np.float32(mat.WHITE) @ M, 0, 1) * 8192 + .5).astype('u2')].mean(2)
            b = cv2.GaussianBlur(b, (49, 49), 6)[q]
            m &= b < least[r]
            least[r][m] = b[m]
    del p
np.save(out + '/least2.npy', least)
np.save(out + '/high.npy', high)
np.savez(out + '/cuts.npz', cuts=cuts, L=np.array(L))
print(s, 'traced', len(L), flush=True)
