"""Line 2 by own code, over the whole picture: what moved, how far from the discs of the listed mends (their r, and r + 16 where a mend may end), ground lit or newly black; the hashes. Keeps the window's part of both files."""
from base import *
import tifffile, hashlib
a, b = (tifffile.memmap(p, mode='r') for p in (CHOSEN, TRIAL)); print(a.shape, a.dtype, b.shape, [hashlib.sha256(p.read_bytes()).hexdigest()[:12] for p in (CHOSEN, TRIAL)]); H, W = a.shape[:2]; mv = np.zeros((H, W), np.uint8); lit = dark = ground = 0; big = 0
for y in range(0, H, 256): p, q = np.asarray(a[y:y + 256]), np.asarray(b[y:y + 256]); d = p != q; mv[y:y + 256] = d.any(-1); z, k = (p == 0).all(-1), (q == 0).all(-1); ground += int(z.sum()); lit += int((z & ~k).sum()); dark += int((k & ~z).sum()); big = max(big, int(np.abs(np.int32(p) - q).max()))
i, j = np.nonzero(mv); d = np.min([np.hypot(j - m['x'], i - m['y']) - m['r'] for m in MENDS], 0); print('moved', len(i), 'most', round(big / 257, 1), 'ground px', ground, 'lit', lit, 'newly black', dark, '| px past the listed r: farthest', round(float(d.max()), 1), {k: int((d > k).sum()) for k in (0, 16, 20, 36, 52)}, '| box', (int(j.min()), int(i.min()), int(j.max()), int(i.max())), 'window', (X0, Y0, WW, HH))
for n, v in (('chosen', a), ('trial', b)): np.save(O / f'{n}.npy', np.asarray(v[Y0:Y0 + HH, X0:X0 + WW]))
