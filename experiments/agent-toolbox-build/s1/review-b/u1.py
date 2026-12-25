"""The pit lane's round 2 forms (read only) on the ground bound at 12 DN, and the sixth line in its shown form, for cure 2 and for them."""
import sys; sys.path.insert(0, 'G:/strehl-work/tb-review-s1b/py/new'); from common import *
from scipy import ndimage as nd; import cv2, os
L = pathlib.Path('G:/strehl-work/qf-pitdiscs/r2/run') / W / 'out'; A = np.load(O / 'my-rule.npy'); print(W, 'same today in both stores:', float(np.abs(np.load(L / 'my-rule.npy') - A).max()))
Gs = lambda v, s: cv2.GaussianBlur(v, (0, 0), s, borderType=cv2.BORDER_REPLICATE); hp = lambda v: v - Gs(v, 3)
f = Gs(A[..., 1].copy(), 6); lab, n = nd.label(f < 12); sz = nd.sum(f < 12, lab, range(1, n + 1)); g = lab == 1 + int(np.argmax(sz)); d = nd.distance_transform_edt(g); inn = np.zeros_like(g); inn[32:-32, 32:-32] = True; m = np.load(O / 'v-c2-mask.npy') > .5; k = (f <= 12) & m & inn
local = lambda v: np.sqrt(Gs(hp(v) ** 2, 4)); base = local(A[..., 1].copy())
print('ground under 12 DN: %d px' % g.sum())
for q, p in (('cure 2', O / 'v-c2.npy'), ('one-pass', O / 'v-one4.npy'), ('U1', L / 'v-U1.npy'), ('U3', L / 'v-U3.npy'), ('MUST FAIL, today and noise of half a plane', None)):
    if p is not None and not p.exists(): continue
    v = np.load(p) if p else (A + (np.random.default_rng(4).standard_normal(A.shape) * .5 * np.sqrt(1.8 + .4 * np.maximum(A, 0))).astype('f4')); r = local(v[..., 1].copy()) / np.maximum(base, .05)
    print('  %-42s ground, rings 0-8 .. over 128:' % q, [round(float(max((v[x].astype(float) - A[x]).mean(0), key=abs)), 3) if x.any() else None for a, b in ((0, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 9999)) for x in [g & inn & (d > a) & (d <= b)]], '| fine spread as shown on dark parts, over today: median %.2f, 1 in 20 over %.2f' % tuple(np.quantile(r[k], (.5, .95))))
