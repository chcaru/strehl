"""The planes behind one place, beside the merge.  python series.py <subject> <folder> <x,y in cuts> <out.jpg> <centre x,y> <zoom> <plane> ...
Also prints, for a 9 px box at the centre, the merge's light before the finish and which planes hold that light in all three colours."""
import mat  # first: it sets the thread limits
import sys
import cv2
import numpy as np

mat.guard()
s, out = sys.argv[1:3]
X0, Y0 = mat.corner(s)
z = np.load(out + '/cuts.npz')
L = [tuple(p) for p in z['L']]
x, y = map(int, sys.argv[3].split(','))
cx, cy = map(int, sys.argv[5].split(','))
i = min(range(len(L)), key=lambda i: abs(L[i][0] - x) + abs(L[i][1] - y))
x, y = (int(v) for v in L[i])
c = z['cuts'][i]
M = np.array(mat.MATRIX[s], 'f4').T
r = np.s_[y - Y0 - 64:y - Y0 + 64, x - X0 - 64:x - X0 + 64]
w = np.array(mat._window(s).whole[r])
j, k = cx - x + 64, cy - y + 64
box = np.s_[k - 4:k + 5, j - 4:j + 5]
a, B = w[box].mean((0, 1)), c[:, k - 4:k + 5, j - 4:j + 5].astype('f4').mean((1, 2))
off = np.abs(B - a).max(1) / (a.max() + 50)
print((cx, cy), 'merge', a.round(), 'own', np.load(out + '/own2.npy', mmap_mode='r')[cy - Y0, cx - X0], 'planes within 7 %:', np.flatnonzero(off < .07).tolist(), 'least', B.min(0).round(), 'most', B.max(0).round())
print('  green by plane, every 6th', [(q, round(float(B[q, 1]))) for q in range(0, len(B), 6)])
zoom = int(sys.argv[6])
cells = [mat.show(np.array(mat.finished(s)[r]))] + [mat.show((c[int(q)] / mat.WHITE).astype('f4') @ M) for q in sys.argv[7:]]
cells = [v.copy() for v in cells]
for v in cells:
    v[k, j - 2:j + 3] = v[k - 2:k + 3, j] = 255
im = [mat.row(cells[q:q + 5], (['merge'] + ['plane ' + p for p in sys.argv[7:]])[q:q + 5], zoom) for q in range(0, len(cells), 5)]
W = max(v.shape[1] for v in im)
cv2.imwrite(sys.argv[4], np.vstack([np.pad(v, ((0, 0), (0, W - v.shape[1]), (0, 0))) for v in im])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
