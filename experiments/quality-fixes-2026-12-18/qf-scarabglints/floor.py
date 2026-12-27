"""Is the pink spot the last clamp's floor? python -B floor.py     px by px: the merge against the least of all planes, by colour, in the spot and round it"""
from base import *

name, X, Y, r = 'scarab-3', 3240, 2706, 24; w = arms.place(name, 256); x0, y0 = w.where(0, 0); f = window(name); fx, fy = f.where(0, 0)
q = np.s_[Y - fy - r:Y - fy + r, X - fx - r:X - fx + r]; P = np.stack([f.planes[k][q].astype(np.float32).copy() for k in range(len(f.frames))]); lo, k = P.min(0), P.argmin(0)
s = np.s_[Y - y0 - r:Y - y0 + r, X - x0 - r:X - x0 + r]; i, j = np.mgrid[-r:r, -r:r]; spot = np.hypot(i, j) < 6
sharp = P[130]
for a in ('cure', 'on', 'both'):
    v = np.load(G / 'out' / f'merge-{name}-{a}.npy', mmap_mode='r')[s]; at = v <= lo * 1.02 + 2
    print(f'{a}: at the least of all planes, red green blue: in the spot ' + ' '.join(f'{at[spot][:, c].mean():.0%}' for c in range(3)) + ', round it ' + ' '.join(f'{at[~spot][:, c].mean():.0%}' for c in range(3))
          + ' | light over the sharp shot: ' + ' '.join(f'{v[spot][:, c].mean() / sharp[spot][:, c].mean():.2f}' for c in range(3)))
print('the planes that hold the least green of the spot:', np.unique(k[spot][:, 1], return_counts=True), '; red:', np.unique(k[spot][:, 0], return_counts=True))
m = strip(MASTER['today'], Y - 2, X - 2, 5, 5).mean((0, 1)) @ np.array([[.37995, .07835, .01125], [.09975, .68850, .07878], [.08078, .23315, .29859]], np.float32); print('today\'s whole master there: R/G %.2f, green %.0f DN' % (m[0] / m[1], m[1] * 14848))
