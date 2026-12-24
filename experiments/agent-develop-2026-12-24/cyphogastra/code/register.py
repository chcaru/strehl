"""python register.py : where the crossed capture lies against the harsh one. Blocks of 512 px on the animal, phase correlation of the fine structure of log light (3 to 12 px), then one plain fit.
Writes src/crossed/shift.json: shift of the whole, and what is left block by block."""
import cv2, json, numpy as np, tifffile
from where import W
cv2.setNumThreads(4); DN = 14848.
A = np.load(W + 'm/floor/up.npy', mmap_mode='r'); B = np.rot90(tifffile.TiffFile(W + 'src/crossed/master.tiff').pages[0].asarray(), 1); M = np.load(W + 'm/floor/mask4.npy')
def f(m, x, y, n): v = np.log2(np.maximum(np.asarray(m[y:y + n, x:x + n]) * DN, 0).mean(-1).astype(np.float32) + 6); return cv2.GaussianBlur(v, (0, 0), 1.5) - cv2.GaussianBlur(v, (0, 0), 8)
n = 512; w = cv2.createHanningWindow((n, n), cv2.CV_32F); R = []
for y in range(256, 9504 - n, 256):
    for x in range(0, 6336 - n, 256):
        if M[y // 4:(y + n) // 4, x // 4:(x + n) // 4].mean() < .6: continue
        (dx, dy), r = cv2.phaseCorrelate(f(A, x, y, n), f(B, x, y, n), w); R.append((x + n / 2, y + n / 2, dx, dy, r))
R = np.array(R); k = R[:, 4] > np.percentile(R[:, 4], 30); med = np.median(R[k, 2:4], 0); k &= np.hypot(*(R[:, 2:4] - med).T) < 4
P = np.c_[np.ones(k.sum()), (R[k, 0] - 3168) / 1000, (R[k, 1] - 4752) / 1000]; fit = np.linalg.lstsq(P, R[k, 2:4], rcond=None)[0]; left = R[k, 2:4] - P @ fit
print('blocks', len(R), 'used', k.sum(), 'median shift', med.round(2), 'response', np.median(R[:, 4]).round(2)); print('fit: shift, per 1000 px of x, of y'); print(fit.round(3)); print('left over, rms px', left.std(0).round(2), '; after one plain shift', (R[k, 2:4] - med).std(0).round(2))
json.dump(dict(shift=med.tolist(), fit=fit.tolist(), blocks=R[k].tolist()), open(W + 'src/crossed/shift.json', 'w'))
