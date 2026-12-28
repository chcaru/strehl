"""The candidate: which px of the merge and of the finished file differ from the newer final, are they in the mask, what light do they hold, the ground, the JPG."""
from base import *
from PIL import Image; Image.MAX_IMAGE_PIXELS = None
up = lambda f: np.rot90(tifffile.memmap(f, mode='r'), 1)
A, B, O_ = up(MNEW), up(MCAND), up(ON); m = np.load(A_ / 'final/merge/mask.npy', mmap_mode='r'); print('mask', m.shape, m.dtype); H, W = A.shape[:2]
ch = np.zeros((H, W), bool); same = tot = between = 0; worst = 0.
for y in range(0, H, 512):
    a, b = np.asarray(A[y:y + 512]), np.asarray(B[y:y + 512]); d = (a.view(np.uint32) != b.view(np.uint32)).any(-1); ch[y:y + 512] = d
    if d.any():
        o, k = np.asarray(O_[y:y + 512])[d], np.asarray(m[y:y + 512], np.float32)[d]; k = k / (255 if m.dtype == np.uint8 else 1); e = a[d] + (o - a[d]) * k[:, None]; worst = max(worst, float((np.abs(b[d] - e) / np.maximum(e, 1e-4)).max())); same += int((b[d] == o).all(-1).sum())
print('px of the merge that differ', int(ch.sum()), '; outside the mask', int((ch & ~(np.asarray(m) > 0)).sum()), '; the one-exposure merge bit for bit at', same, '; farthest from newer + mask x (one-exposure - newer), share of light', worst)
n, lab, st, mid = cv2.connectedComponentsWithStats(cv2.dilate(ch.astype(np.uint8), np.ones((5, 5), np.uint8)), connectivity=8); print('in', n - 1, 'patches; largest px', sorted(st[1:, 4].tolist())[-5:])
P, Q = pic(NEW), pic(CAND); h, w = P.shape[:2]; f = np.zeros((h, w), np.uint8); f[:, 44:44 + W] = ch[181:181 + h][:, :w - 44]; print('all changed px lie in the finished frame:', int(f.sum()) == int(ch.sum())); dist = cv2.distanceTransform(1 - f, cv2.DIST_L2, 5)
D = np.zeros((h, w), np.float32); x, y_ = np.zeros((h, w), np.uint16), np.zeros((h, w), np.uint16)
for r in range(0, h, 512): p, q = np.asarray(P[r:r + 512]), np.asarray(Q[r:r + 512]); D[r:r + 512] = np.abs(p.astype(np.float32) - q).max(2) / 257; x[r:r + 512], y_[r:r + 512] = p.max(2), q.max(2)
for r in (0, 2, 4, 8, 12, 24, 100, 1000): g = dist > r; print(f'finished, over {r} px from a changed px: {int((D[g] > 0).sum())} differ, over .5 of 255 {int((D[g] > .5).sum())}, over 1: {int((D[g] > 1).sum())}, most {D[g].max():.3f}')
i, j = np.unravel_index((D * (dist > 12)).argmax(), D.shape); print('4c px at', j, i, 'file, dist', dist[i, j], 'newer', P[i, j] / 257, 'candidate', Q[i, j] / 257)
lit = (x == 0) & (y_ > 0); an = cv2.distanceTransform((x <= 8 * 257).astype(np.uint8), cv2.DIST_L2, 5)
for i, j in np.argwhere(lit): print('newly lit px at', j, i, 'codes of 65535', Q[i, j], 'to a changed px', round(float(dist[i, j]), 1), 'to the animal (over 8)', round(float(an[i, j]), 1), 'to the next lit px of the newer', round(float(np.hypot(*(np.argwhere(x[i-40:i+41, j-40:j+41] > 0) - 40).T).min()), 1))
print('newly black', int(((x > 0) & (y_ == 0)).sum()), '| black px newer', int((x == 0).sum()), 'candidate', int((y_ == 0).sum()))
J, K = np.asarray(Image.open(NEW.with_suffix('.jpg'))), np.asarray(Image.open(CAND.with_suffix('.jpg'))); print('JPG', J.shape, K.shape)
for i, j in np.argwhere(lit): print('   JPG there, newer', J[i, j], 'candidate', K[i, j])
jj = np.abs(J.astype(np.int16) - K).max(2); g = dist > 24; print('JPG: over 24 px off: px over 2 of 255', int((jj[g] > 2).sum()), 'most', int(jj[g].max()), '; black in both TIFFs and over 0 in JPG, newer', int((J.max(2)[(x == 0)] > 0).sum()), 'candidate', int((K.max(2)[y_ == 0] > 0).sum()), 'most', int(J.max(2)[x == 0].max()), int(K.max(2)[y_ == 0].max()))
np.save(R / 'out/changed.npy', f)
