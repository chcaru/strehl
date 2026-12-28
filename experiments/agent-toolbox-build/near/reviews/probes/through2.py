"""Points 3 and 8: the torn glint through the finish, with the column that the owner's sheet lacks: the place's OWN merge laid in the same way."""
from base import *
t = through('green-scarab-a2', on=stack(os.environ['NEAR_MASTER'])); x, y = 4137, 4517
w = window(KEPT / SCARAB[0], at=(x, y), size=400); z = np.load(OUT / 'glint.npz'); P = (x, y, 40)
a = {'the finished picture': t, 'its own merge laid in': t.lay((w, w.whole, P)), 'the mended merge laid in': t.lay((w, z['call'], P)), 'the sharp shot laid in': t.lay((w, 140, P))}
print(row([(v.at(x, y, 110) // 257).astype(np.uint8) for v in a.values()], 3, OUT / 'own-merge.png', titles=list(a)))
i, j = np.indices(t.codes.shape[:2], sparse=True); r = np.hypot(i + t.corner[1] - y, j + t.corner[0] - x)
for n, v in list(a.items())[1:]:
    d = np.abs(v.codes.astype(np.int32) - t.codes).max(-1) / 257.
    print(f'{n}: inside 40 px the middle one {np.median(d[r < 40]):.1f} of 255, 9 in 10 under {np.quantile(d[r < 40], .9):.1f}; beyond 42 px {int((d[r > 42] > 1).sum())} px over 1, most {d[r > 42].max():.1f}, the farthest over 1 at {r[(d > 1)].max():.0f} px')
