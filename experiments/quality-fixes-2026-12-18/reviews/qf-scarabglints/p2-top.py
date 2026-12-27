"""What the SHOTS say of glints, with no merge in it: for each px the greatest light of any photosite over all planes, 1 = clipped; and by the pair of
sharp planes of each cell (pairs.py) their mean and their plane number."""
from rv import *
for name in NAMES:
    w = inner(name); h, wd = w.shape; top = np.zeros((h, wd), np.float32)
    for k in range(len(w.numbers)):
        np.maximum(top, np.asarray(w.planes[k], np.float32).max(2) / 14848, out=top)
    np.save(R / 'out' / f'top-{name}.npy', top); print(name, 'px over .6', f'{np.mean(top > .6):.2%}', 'clipped', f'{np.mean(top > 1):.2%}', flush=True)
