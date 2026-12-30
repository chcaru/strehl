"""look.py RUN OUT [x0 y0 x1 y1] [zoom] [gain]: before | after of a run in native px, one light, and where new steps stand."""
import sys, pathlib
import numpy as np, cv2
from PIL import Image
R = pathlib.Path(sys.argv[1]); out = sys.argv[2]; n = [float(v) for v in sys.argv[3:]]
a, b = np.load(R/'before.npy', mmap_mode='r'), np.load(R/'after.npy', mmap_mode='r')
def code(v, top): v = np.clip(np.nan_to_num(np.asarray(v, np.float32))/top, 0, 1); return np.where(v <= .0031308, v*12.92, 1.055*np.maximum(v, 1e-9)**(1/2.4)-.055)*255
import os; top = float(os.environ.get('TOP') or max(float(np.percentile(np.asarray(a[::4, ::4]), 99.5)), 1e-6))
if a.shape != b.shape: print('shapes', a.shape, b.shape)
H, W = a.shape[:2]
box = [int(v) for v in n[:4]] or [0, 0, W, H]; zoom = int(n[4]) if len(n) > 4 else 1; gain = n[5] if len(n) > 5 else 1
x0, y0, x1, y1 = max(box[0],0), max(box[1],0), min(box[2],W), min(box[3],H)
A, B = code(a[y0:y1, x0:x1], top/gain), code(b[y0:y1, x0:x1], top/gain)
moved = np.abs(B-A).max(-1)
ys, xs = np.nonzero(moved > 1.5)
print(f'{R.name} {W}x{H} top {top:.4g}; crop {x0},{y0},{x1},{y1}; {100*(moved>1.5).mean():.2f} % of px moved by over 1.5 codes' + (f', in x {xs.min()+x0}..{xs.max()+x0}, y {ys.min()+y0}..{ys.max()+y0}' if len(xs) else ''))
# new steps: along-edge mean of the step in after less that in before, 9 px long
def steps(C, t):
    g = C.mean(-1); g = g.T if t else g
    s = np.zeros_like(g); s[:, 1:] = g[:, 1:]-g[:, :-1]
    s = np.abs(cv2.blur(s, (1, 9))); return s.T if t else s
new = np.max([steps(B, t)-steps(A, t) for t in (0, 1)], 0); new[:6]=new[-6:]=0; new[:, :6]=new[:, -6:]=0
m = new.copy(); got = []
for _ in range(8):
    y, x = np.unravel_index(m.argmax(), m.shape)
    if m[y, x] < 4: break
    got.append((int(x+x0), int(y+y0), round(float(m[y, x]), 1))); m[max(y-25,0):y+26, max(x-25,0):x+26] = 0
print('new steps (x, y, codes):', got)
z = lambda C: np.repeat(np.repeat(C, zoom, 0), zoom, 1)
im = np.concatenate([z(A), np.full((A.shape[0]*zoom, 8, 3), 90.), z(B)], 1 if A.shape[1]*2*zoom <= 1500 or A.shape[0]*zoom > 700 else 0) if (A.shape[1]*2*zoom <= 1500 or A.shape[0]*zoom > 700) else np.concatenate([z(A), np.full((8, A.shape[1]*zoom, 3), 90.), z(B)], 0)
Image.fromarray((im+.5).astype(np.uint8)).save(out); print(out, im.shape[1], 'x', im.shape[0])
