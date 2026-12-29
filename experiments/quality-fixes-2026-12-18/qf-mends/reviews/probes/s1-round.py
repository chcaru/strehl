"""The second round (ROUND=2): what it changed against the first candidate, and only that. Whether the lane's `every_part` is right: held against the px that did move, and against
the reviewer's own writing of the parts (base.parts_two)."""
from base import *
who, rows, new, ch = parts_two(True); N, B, C = pic('newer'), pic('first'), pic('candidate'); S1, S2 = np.load(A / 'round-1/finished-shots-whole.npy', mmap_mode='r'), pic('shots-whole'); D = np.zeros(who.shape, np.float32); shots = 0
for y in range(0, len(D), 512): D[y:y + 512] = np.abs(np.float32(B[y:y + 512]) - C[y:y + 512]).max(2) / 257
print('mends', len(rows), 'px of parts', int((who >= 0).sum()), 'added', int(new.sum())); np.save(O / 'round.npy', D)
places = [(x, y, r + 1, 'disc') for n in ch.HOLD for x, y, r in ch.HOLD[n]] + [(x, y, 45, 'carried') for n in ch.CUT for x, y in ch.CUT[n]]
near = np.zeros(who.shape, np.uint8)
for x, y, r, k in places: cv2.circle(near, (x, y - Y), r + 12, 1, -1); s = np.s_[y - Y - r - 12:y - Y + r + 13, x - r - 12:x + r + 13]; print((x, y), k, 'px over 1 step, first to second:', int((D[s] > 1).sum()), 'most', round(float(D[s].max()), 1))
o = (D > .5) & (near == 0); print('moved by over half a step elsewhere:', int(o.sum()), 'most', round(float(D[near == 0].max()), 2), [(int(q[1]), int(q[0]) + Y) for q in np.argwhere(o)[:8]])
import importlib.util
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-mends\experiments\quality-fixes-2026-12-18\qf-mends')
z = np.zeros(who.shape, np.float32)
for y in range(0, len(z), 512): z[y:y + 512] = np.abs(np.float32(N[y:y + 512]) - C[y:y + 512]).max(2) / 257
far = cv2.distanceTransform((who < 0).astype(np.uint8), cv2.DIST_L2, 5); print('newer to second: over 7 steps outside the parts:', int(((z > 7) & (who < 0)).sum()), '; most outside', round(float(z[who < 0].max()), 1), '; over half a step outside', int(((z > .5) & (who < 0)).sum()), '; furthest', round(float(far[(z > 0) & (who < 0)].max())))
