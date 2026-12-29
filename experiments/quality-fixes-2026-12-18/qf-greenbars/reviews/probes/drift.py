"""How far does a place of the picture move on the sensor from plane to plane? If a filled row stays under it, the next plane has no blue to give."""
from base import *
r = np.array([sensor(n, True)[0] for n in NUM]); k = np.array([kind(x) for x in r]) == 0; d = np.diff(r, axis=0)
print('rows moved a plane: middle %.2f, 5 and 95 %% %.2f %.2f; edge to edge of the window over all planes %.0f to %.0f' % (np.median(d), *np.percentile(d, [5, 95]), *(np.ptp(r[:, [0, -1]], 0))))
for o in (1, 2, 3, 4, 5, 6, 8): print(f'on a filled row now, and on one {o} planes on too: {k[o:][k[:-o]].mean():.2f}')
print('row at the middle, every 8th plane', np.round(r[::8, WI // 2] - r[65, WI // 2], 1).tolist())
