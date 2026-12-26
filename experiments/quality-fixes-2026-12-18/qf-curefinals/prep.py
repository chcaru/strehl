"""python prep.py beetle|scarab base|new : the master upright as up.npy, in strips; for the scarab also up3.npy and depth-up.npy, as its prep.py makes them."""
from common import *
s, c = sys.argv[1:]; D = Z / 'data' / (s + '-' + c); D.mkdir(exist_ok=True); [(D / q).mkdir(exist_ok=True) for q in ('look', 'out')]
m = tifffile.memmap(MASTER[s, c], mode='r'); o = np.lib.format.open_memmap(D / 'up.npy', mode='w+', dtype=np.float32, shape=(H, W, 3))
for y in range(0, W, 256): o[:, y:y + 256] = np.rot90(np.asarray(m[y:y + 256]), 1)
o.flush()
if s == 'scarab':
    q = np.empty((H // 3, W // 3, 3), np.float32)
    for y in range(0, H, 384): a = np.asarray(o[y:y + 384]); q[y // 3:y // 3 + a.shape[0] // 3] = a.reshape(a.shape[0] // 3, 3, W // 3, 3, 3).mean((1, 3))
    np.save(D / 'up3.npy', q); np.save(D / 'depth-up.npy', np.stack([np.rot90(p, 1) for p in tifffile.imread(os.path.dirname(MASTER[s, c]) + '/result.depth.tif')]).astype(np.float32))
print(s, c, 'ready')
