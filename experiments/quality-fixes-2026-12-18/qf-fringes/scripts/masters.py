"""qf-fringes: offset maps of finished or unrestored masters. python -I masters.py <out dir> name=<master.tiff> ...
Writes <name>.npy (fr.tiles) and prints fr.summary over the sharper half of the lit tiles, in camera colour and in BT.709."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np, fr
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for s in sys.argv[2:]:
    n, p = s.split('=', 1); a = fr.master(p); c = fr.cam(a); t = fr.tiles(c); np.save(out / (n + '.npy'), t)
    for l in fr.summary(t, n): print(l, flush=True)
    if '709' in n: t = fr.tiles(np.ascontiguousarray(a)); np.save(out / (n + '-709.npy'), t); print(*fr.summary(t, n + ' BT.709'), sep='\n', flush=True)
