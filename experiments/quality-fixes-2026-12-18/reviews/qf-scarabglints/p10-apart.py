"""Four finished pictures: chosen (the owner's set of 12-26), old (the author's 'newest finished'), same (the cure through the same finish and answers), new (the trial). Where do they part? The ground."""
from rv import *
import tifffile, hashlib
F = {'chosen': 'G:/strehl-work/finals-2026-12-26/green-scarab-a2.tif', 'old': 'G:/strehl-work/finals-2026-12-26-second-read/green-scarab-a2.tif', 'same': R / 'final/same.tif', 'new': HIS.parent / 'finished-TRIAL-3/scarab-glints-TRIAL.tif'}
V = {}
for k, f in F.items():
    if not (R / f'out/{k}.npy').exists(): np.save(R / f'out/{k}.npy', tifffile.imread(f))
    V[k] = np.load(R / f'out/{k}.npy', mmap_mode='r'); print(k, V[k].shape, V[k].dtype, hashlib.file_digest(open(f, 'rb'), 'sha256').hexdigest()[:16])
H, W = V['new'].shape[:2]; X, Y = 44, -181; m = np.rot90(np.load(HIS.parent / 'mixed-TRIAL-3/mask.npy', mmap_mode='r'), 1); mm = np.zeros((H, W), np.uint8); h, w = min(H, m.shape[0] - 181), min(W - 44, m.shape[1]); mm[:h, 44:44 + w] = m[181:181 + h, :w]; np.save(R / 'out/mask-file.npy', mm)
K = {k: v.max(2) for k, v in V.items()}
for a, b in (('same', 'new'), ('old', 'same'), ('old', 'new'), ('chosen', 'old'), ('chosen', 'new')):
    D = np.zeros((H, W), np.float32)
    for y in range(0, H, 512): D[y:y + 512] = np.abs(V[a][y:y + 512].astype(np.float32) - V[b][y:y + 512]).max(2) / 257
    an = (K[a] > 0) | (K[b] > 0); far = cv2.dilate((mm > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) == 0
    print(f'\n## {a} -> {b}: under the mask over 8: {(D[mm > 0] > 8).mean():.1%}, most {D[mm > 0].max():.0f} | outside: over 0: {(D[(mm == 0) & an] > 0).mean():.3%}, over 1: {((D > 1) & (mm == 0)).sum()} px, over 8: {((D > 8) & (mm == 0)).sum()} px, most {D[mm == 0].max():.1f}')
    n, l, s, c = cv2.connectedComponentsWithStats(((mm == 0) & (D > 4)).astype(np.uint8), None, None, None, 8, cv2.CV_32S); o = np.argsort(-s[1:, 4])[:8] + 1; print('   outside, largest over 4 (px, x, y of the merge, box):', [(int(s[i, 4]), int(c[i][0]) - X, int(c[i][1]) - Y, int(s[i, 2]), int(s[i, 3])) for i in o])
    bl = K[a] == 0; d = cv2.distanceTransform(bl.astype(np.uint8), 2, 5); q = bl & (K[b] > 0); print(f'   ground: black in {a}, lit in {b}: {q.sum()} px, over 1 of 255: {(q & (K[b] > 257)).sum()}, brightest {K[b][q].max() / 257 if q.any() else 0:.1f}, over 2 px off {(q & (d > 2)).sum()}, over 24 px off {(q & (d > 24)).sum()}; the other way {((K[a] > 0) & (K[b] == 0)).sum()}', flush=True)
for k in V: print(k, 'black px', int((K[k] == 0).sum()), 'corners', [int(K[k][i, j]) for i, j in ((0, 0), (0, -1), (-1, 0), (-1, -1))])
