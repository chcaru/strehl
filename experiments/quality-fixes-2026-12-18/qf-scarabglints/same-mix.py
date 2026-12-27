"""Two mixes of the same two masters: where do they differ? python -B same-mix.py <old folder> <new folder>      every px of both files, strip by strip, bit for bit"""
from base import *
import tifffile
A, B = (tifffile.memmap(pathlib.Path(a) / 'master.tiff', mode='r') for a in sys.argv[1:3]); m, n = (np.load(pathlib.Path(a) / 'mask.npy', mmap_mode='r') for a in sys.argv[1:3]); H, W = A.shape[:2]; d = np.zeros((H, W), np.uint8)
for y in range(0, H, 512): d[y:y + 512] = (np.asarray(A[y:y + 512]).view(np.uint32) != np.asarray(B[y:y + 512]).view(np.uint32)).any(-1) | (np.asarray(m[y:y + 512]) != np.asarray(n[y:y + 512])) * 2
u = np.ascontiguousarray(np.rot90(d, 1))
k, l, s, c = cv2.connectedComponentsWithStats((cv2.dilate((u > 0).astype(np.uint8), np.ones((9, 9), np.uint8))), None, None, None, 8, cv2.CV_32S); print(f'px whose light differs: {int((u == 1).sum() + (u == 3).sum())}; whose mask differs: {int((u >= 2).sum())}; in {k - 1} places')
for i in range(1, k): q = (l == i) & (u > 0); yy, xx = np.nonzero(q); print(f'   x {xx.min()} to {xx.max()}, y {yy.min()} to {yy.max()}: {q.sum()} px')
out = u > 0; out[7861 - 12:7861 + 13, 1895 - 12:1895 + 13] = False; out[6098 - 20:6166 + 21, 4994 - 20:5008 + 21] = False; print('px that differ outside the two boxes:', int(out.sum()))
