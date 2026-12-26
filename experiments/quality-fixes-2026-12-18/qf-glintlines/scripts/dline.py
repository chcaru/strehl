import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r8 import *
F0 = ME/'fin/beetle'; X, Y = 3072, 2560; import json; X, Y = json.loads((F0/'origin.json').read_text())[:2]; A = {k: np.load(F0/f'{k}.npy', mmap_mode='r') for k in ('layer-off', 'today', 'today+guard', 'ring-8')}; print({k: v.shape for k, v in A.items()}, X, Y)
R = []
for x, y in ((4925, 3714),):
    row = []
    for k, v in A.items():
        c = np.array(v[y-Y-28:y-Y+28, x-X-28:x-X+28], dtype=float); print(k, 'across', np.round(c[28, 8:48, 1]*1000).astype(int)); u = np.uint8(255*np.clip(c/c[..., 1].max()*1.2, 0, 1)**.5).repeat(7, 0).repeat(7, 1); cv2.putText(u, k, (3, 14), 0, .5, (255,)*3, 1); row.append(u)
    R.append(np.hstack(row))
cv2.imwrite('work/dline.png', np.vstack(R)[..., ::-1])
