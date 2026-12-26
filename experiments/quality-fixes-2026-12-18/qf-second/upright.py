"""Upright copies of the masters in the scratch folder, so that a strip is one read and not a walk over the whole file.   python -B upright.py"""
from lib import *
(ME / 'up').mkdir(exist_ok=True)
for c in ('harsh', 'crossed'):
    for a in have(c):
        f = ME / 'up' / f'{c}-{a}.npy'
        if a == 'cure3' or f.exists(): continue
        s = tifffile.memmap(where(c, a) / 'master.tiff', mode='r'); o = np.lib.format.open_memmap(f, 'w+', 'f4', (H, W, 3)); o[:] = np.rot90(np.asarray(s)); o.flush(); print(f.name, flush=True)
