"""Line 3. python ground.py beetle|scarab [grown] : the black ground and the flat dark skin, new finished picture against the chosen one. grown: the must-fail."""
from common import *
from view import pic
s = sys.argv[1]; A, B = pic(s, 'old'), pic(s, 'new'); Hh, Ww = A.shape[:2]; assert A.shape == B.shape; ex, ey = OFF[s]
al = np.load(Z / ('data/%s-base/%s' % (s, 'alpha-deep.npy' if s == 'beetle' else 'alpha.npy')), mmap_mode='r'); print(s, A.shape, B.shape, A.dtype, 'matte', al.shape, al.dtype)
# the animal of the chosen picture is what is lit in it: largest pieces of px over 0
lit = np.zeros((Hh, Ww), np.uint8); new = np.zeros((Hh, Ww), np.uint8); top = np.zeros((Hh, Ww), np.uint16)
for y in range(0, Hh, 512): a, b = np.asarray(A[y:y + 512]), np.asarray(B[y:y + 512]); lit[y:y + 512] = a.max(-1) > 0; new[y:y + 512] = b.max(-1) > 0; top[y:y + 512] = b.max(-1)
if len(sys.argv) > 2: n2 = cv2.dilate(new, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))); top[(n2 > 0) & (new == 0)] = 257; new = n2
print('px lit: chosen %d new %d of %d' % (lit.sum(), new.sum(), lit.size)); d = cv2.distanceTransform(1 - lit, cv2.DIST_L2, 5)
g = (lit == 0) & (new > 0); print('black in the chosen, lit in the new: %d px, over 1/255: %d, over 8/255: %d, brightest %.1f/255; farthest %.0f px; over 24 px away: %d; lit in the chosen, black in the new: %d' % (g.sum(), (g & (top > 257)).sum(), (g & (top > 8 * 257)).sum(), top[g].max() / 257 if g.any() else 0, d[g].max() if g.any() else 0, (g & (d > 24)).sum(), ((lit > 0) & (new == 0)).sum()))
n, l, st, mid = cv2.connectedComponentsWithStats((g & (top > 257)).astype(np.uint8)); L = sorted([(int(st[i, 4]), int(mid[i][0]) - ex, int(mid[i][1]) - ey, round(float(top[l == i].max() / 257)) if st[i, 4] > 60 else 0, round(float(d[st[i,1]:st[i,1]+st[i,3], st[i,0]:st[i,0]+st[i,2]].max()))) for i in range(1, n) if st[i, 4] > 60], reverse=True); print(len(L), 'pieces over 60 px (px, x, y, brightest, farthest):', L[:14])
if len(sys.argv) < 3:
    json.dump([t[1:3] for t in L[:12]], open(Z / ('list-%s-ground.json' % s), 'w'))
    P = dict(beetle=((6168, 5592), (5592, 3432), (4056, 8808), (840, 7224)), scarab=((5256, 5592), (2760, 8712), (2184, 648), (1176, 6216)))[s]; rng = np.random.default_rng(1)
    def grain(v): v = v.astype(np.float32).mean(-1) / 257; return float((cv2.GaussianBlur(v, (0, 0), .8) - cv2.GaussianBlur(v, (0, 0), 3))[12:-12, 12:-12].std())
    for x, y in P:
        w = np.s_[y + ey - 36:y + ey + 36, x + ex - 36:x + ex + 36]; a, b = np.asarray(A[w]), np.asarray(B[w]); ga, gb = grain(a), grain(b); v = b.astype(np.float32).mean(-1) / 257; k = .25
        z = rng.standard_normal(b.shape[:2]).astype(np.float32); z /= max(grain(np.repeat(z[..., None], 3, -1) * 257), 1e-6); print('flat %d,%d mean %.1f/%.1f grain old %.3f new %.3f ratio %.2f ; must fail %.2f' % (x, y, a.mean() / 257, b.mean() / 257, ga, gb, gb / ga, grain(b + z[..., None] * gb * 257 * .6) / ga))
