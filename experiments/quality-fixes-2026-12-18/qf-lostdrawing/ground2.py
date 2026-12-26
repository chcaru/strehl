"""What the change on the scarab's bare ground is made of: by colour, and the share of px that change at all.   python -B ground2.py"""
from common import *
from folds import folder, slug
f = folder('scarab')
x0, y0, _, _ = corner(opened('scarab').wide)
s = np.s_[5299 - y0 - 256 - 90:5299 - y0 - 256 + 90, 4763 - x0 - 256 - 20:4763 - x0 - 256 + 90]
t, lo = np.load(f / 'today.npy')[s], np.load(f / 'low.npy')[s]
print('today', t.mean((0, 1)).round(2), 'at the least', (t <= lo).mean((0, 1)).round(3))
for a in ('haze', 'pits', 'one exposure', 'per level'):
    v = np.load(f / (slug(a) + '.npy'))[s]
    d = v - t
    print('%-13s mean change by colour %s; px changed %s; 1, 50, 99 %% %s; at the least %s' % (a, d.mean((0, 1)).round(3), (d != 0).mean((0, 1)).round(3), np.percentile(d, (1, 50, 99)).round(2), (v <= lo).mean((0, 1)).round(3)))
