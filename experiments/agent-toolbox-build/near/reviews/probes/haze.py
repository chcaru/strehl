"""Point 1 again: the torn glint under the haze rule, which the finished picture's master had and this window's fill had not."""
from base import *
X, Y = 4137, 4517; w = window(KEPT / SCARAB[0], at=(X, Y), size=400); H = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
with card('haze'): t = fold(w, H, filled_by=w.build); a = fold(w, H, inside=(X, Y, 40), into=t, filled_by=w.build)
z = np.load(OUT / 'glint.npz')
for n, v in (('today', t), ('mended', a)): q = drawing(w, v, cell=20).at(X, Y, size=60, plane=140); print(n, q['kept'], q['alike'], a.near[0].planes)
i, j = np.indices(w.shape); on = np.hypot(i + w.where(0, 0)[1] - Y, j + w.where(0, 0)[0] - X) < 28
print('the mended light differs from that of the call without the rule, middle and most, of 1:', [float(f(np.abs(a.light - z['call'])[on] / np.maximum(z['call'][on], 20))) for f in (np.median, np.max)])
