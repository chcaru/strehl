"""The finished trial against the newest finished scarab: python -B finished.py <folder of the mix> <the new .tif> <folder for old.npy, new.npy> [the older .tif]
Ground = px that are pure black in the newest finished picture. It counts those that are lit in the new one, near and far, and what a planted px does to the count.
Then where the two pictures differ, inside and outside the mask: a finish that is measured on the merge can move things where the mix changed nothing."""
from base import *
import tifffile
folder, new, out = (pathlib.Path(a) for a in sys.argv[1:4]); out.mkdir(parents=True, exist_ok=True); X, Y = 44, -181
A, B = (tifffile.imread(f) for f in (sys.argv[4] if len(sys.argv) > 4 else 'G:/strehl-work/finals-2026-12-26-second-read/green-scarab-a2.tif', new)); print('old', A.shape, A.dtype, 'new', B.shape, B.dtype); assert A.shape == B.shape and A.dtype == B.dtype
np.save(out / 'old.npy', A); np.save(out / 'new.npy', B); H, W = A.shape[:2]; one = 257 if A.dtype == np.uint16 else 1; ta, tb = A.max(2), B.max(2); black = ta == 0; d = cv2.distanceTransform(black.astype(np.uint8), cv2.DIST_L2, 5)
def ground(t, say):
    q = black & (t > 0); print(f'{say}: black in the old, lit in the new: {q.sum()} px; over 1 of 255: {(q & (t > one)).sum()}; over 8: {(q & (t > 8 * one)).sum()}; more than 2 px off: {(q & (d > 2)).sum()}; more than 24 px off: {(q & (d > 24)).sum()}; lit in the old, black in the new: {((ta > 0) & (t == 0)).sum()}')
    n, l, s, m = cv2.connectedComponentsWithStats(q.astype(np.uint8)); print('   largest pieces, px, x, y of the merge, brightest of 255:', [(int(s[i, 4]), int(m[i][0]) - X, int(m[i][1]) - Y, round(float(t[l == i].max() / one), 1)) for i in np.argsort(-s[1:, 4])[:6] + 1 if s[i, 4]])
ground(tb, 'as it is'); far = np.argwhere(d > 200)[0]; t = tb.copy(); t[far[0], far[1]] = one; ground(t, 'one px planted')
m = np.rot90(np.load(folder / 'mask.npy', mmap_mode='r'), 1); mm = np.zeros((H, W), np.uint8); mh, mw = m.shape
y0, x0 = max(0, Y), max(0, X); sy, sx = max(0, -Y), max(0, -X); h, w = min(H - y0, mh - sy), min(W - x0, mw - sx); mm[y0:y0 + h, x0:x0 + w] = m[sy:sy + h, sx:sx + w]; np.save(out / 'mask-in-file.npy', mm)
D = np.zeros((H, W), np.float32)
for y in range(0, H, 512): D[y:y + 512] = np.abs(A[y:y + 512].astype(np.float32) - B[y:y + 512]).max(2) / one
near = cv2.dilate((mm > 0).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))) > 0
for name, q in (('under the mask', mm > 0), ('within 8 px of it', near & (mm == 0)), ('elsewhere', ~near & (ta > 0))): v = D[q]; print(f'{name}: {q.sum()} px; mean {v.mean():.2f} of 255; over 2: {(v > 2).mean():.2%}; over 8: {(v > 8).mean():.3%}; most {v.max():.0f}')
n, l, s, c = cv2.connectedComponentsWithStats((~near & (D > 4)).astype(np.uint8), None, None, None, 8, cv2.CV_32S); print('elsewhere, largest pieces over 4 of 255 (px, x, y of the merge, most):', [(int(s[i, 4]), int(c[i][0]) - X, int(c[i][1]) - Y, round(float(D[l == i].max()))) for i in np.argsort(-s[1:, 4])[:14] + 1])
