"""Foreign light over ALL skin of the two windows, not the judged cells only.    python -B skin.py      (light, under 2 GB; after judge.py)
Skin: the beetle's px inside the 'grain' outline; the scarab's window has no ground known to this lane, so every px 32 in from the edge. In both, the light of the planes over 5 DN.
Foreign (Gauss 1.5 px): over the brightest by 20 % and 3 DN. 'near' = of the 17 planes round the cell's sharp pair; 'any' = of every kept plane, which no choice of a pair can spoil."""
import json
import sys
import cv2
import numpy as np
import own
sys.path.insert(0, '../../../../scripts')
import bench      # noqa: E402
S, F = 'G:/strehl-work/tb3-window/store2/', 'G:/strehl-work/qf-hazefine/'
G = lambda v: cv2.GaussianBlur(v, (0, 0), 1.5, borderType=cv2.BORDER_REPLICATE)      # noqa: E731
for t in ('beetle', 'scarab'):
    x, y, w, h = json.load(open(S + t + '/window.json'))['rect']
    near, W = np.load(F + 'out/judge-%s.npz' % t)['top'], bench.Window(S + t)
    skin = np.zeros(near.shape, bool)
    skin[32:-32, 32:-32] = True
    if t == 'beetle':
        skin &= np.load(own.OUT + 'gr/far-grain.npy', mmap_mode='r')[2 * y:2 * (y + h), 2 * x:2 * (x + w)] == 0
    far = np.zeros_like(near)
    for k in range(len(W.frames)):
        far = np.maximum(far, G(own.pic(W._read(k)[:12])))
    skin &= far > 5
    p = {n: own.pic(np.fromfile(F + 'folds/mine-%s-%s/light-card.f32' % (t, a), '<f4').reshape(12, h, w)) for n, a in (('today', 'off'), ('rule of today', 'old'), ('NEW: from size 1', 'new'))}
    p['plant: rule + 2 % haze'] = p['rule of today'] + np.float32(.02) * cv2.GaussianBlur(p['today'], (0, 0), 15)
    print('%s: %d px of skin' % (t, skin.sum()))
    over = lambda v, top: (G(v) > np.maximum(1.2 * top, top + 3))[skin]      # noqa: E731
    was = over(p['rule of today'], near)
    for n, v in p.items():
        a, b = over(v, near), over(v, far)
        print('   %-24s near %.3f %% | any %.3f %% | near: new against the rule %.3f %%, gone %.3f %%' % (n, 100 * a.mean(), 100 * b.mean(), 100 * (a & ~was).mean(), 100 * (was & ~a).mean()))
