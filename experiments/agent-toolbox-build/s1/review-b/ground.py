"""My fifth line again: the scarab's ground with the bound at 12 DN and not at 8, rings from its edge."""
import sys; sys.path.insert(0, 'G:/strehl-work/tb-review-s1b/py/new'); from common import *
from scipy import ndimage as nd; import cv2
A = np.load(O / 'my-rule.npy'); f = nd.gaussian_filter(A[..., 1].astype(float), 6)
for t in (8, 10, 12, 14):
    lab, n = nd.label(f < t); sz = nd.sum(f < t, lab, range(1, n + 1)); g = lab == 1 + int(np.argmax(sz)); d = nd.distance_transform_edt(g); y, x = np.argwhere(g).min(0); Y, X = np.argwhere(g).max(0); print('under %d DN: %d px, from %d, %d to %d, %d, light %.1f' % (t, g.sum(), x + X0, y + Y0, X + X0, Y + Y0, np.median(A[..., 1][g])))
    if t == 12:
        for q in ('v-c2', 'v-c3', 'v-one4', 'bench-c2'):
            v = np.load(O / f'{q}.npy'); print('  ', q, 'mean change in rings 0-8, 8-16, 16-32, 32-64, 64-128, over 128 px, the worst colour:', [round(float(max((v[m].astype(float) - A[m]).mean(0), key=abs)), 3) if m.any() else None for a, b in ((0, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 9999)) for m in [g & (d > a) & (d <= b)]])
x, y = X0, Y0; cv2.imwrite(str(H / f'run/{W}-overview.png'), (np.sqrt(np.clip(A[::3, ::3] * [2, 1, 1.6] / 600, 0, 1)) * 255).astype(np.uint8)[..., ::-1])
