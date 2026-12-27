"""p10-see.py out.png half zoom x,y ...: chosen, the cure through the same finish, the trial, the trial with the mask's edge; and the same four at 1:1 of the double square below when half < 60"""
from rv import *
V = {k: np.load(R / f'out/{k}.npy', mmap_mode='r') for k in ('chosen', 'same', 'new')}; mm = np.load(R / 'out/mask-file.npy', mmap_mode='r'); out, p, z = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); rows = []
for a in sys.argv[4:]:
    x, y = map(int, a.split(',')); X, Y = x + 44, y - 181; s = np.s_[max(Y - p, 0):Y + p, X - p:X + p]
    t = [cv2.resize((np.asarray(v[s]) >> 8).astype(np.uint8)[..., ::-1], None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST) for v in V.values()]; e = t[2].copy(); cv2.drawContours(e, cv2.findContours(cv2.resize((np.asarray(mm[s]) >= 128).astype(np.uint8), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1)
    r = np.hstack([np.pad(v, ((0, 2), (0, 4), (0, 0))) for v in (*t, e)]); bar = np.zeros((15, r.shape[1], 3), np.uint8); cv2.putText(bar, f'{x},{y}: chosen | cure, same finish | trial | edge', (2, 11), 0, .38, (255, 255, 255), 1, cv2.LINE_AA); rows += [bar, r]
cv2.imwrite(out, np.vstack(rows))
