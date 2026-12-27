"""p12-see.py out half zoom x,y ...: cure through the same finish, the trial, the new master through the same finish, the trial with the mask's edge. Two places a row."""
from rv import *
V = [np.load(R / 'out/same.npy', mmap_mode='r'), np.load(R / 'out/new.npy', mmap_mode='r'), np.load(R / 'out/N8.npy', mmap_mode='r')]; mm = np.load(R / 'out/mask-file.npy', mmap_mode='r'); out, p, z = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); rows = []
for a in sys.argv[4:]:
    x, y = map(int, a.split(',')); X, Y = x + 44, y - 181; s = np.s_[Y - p:Y + p, X - p:X + p]; t = [cv2.resize((np.asarray(v[s]) >> (8 if v.dtype == np.uint16 else 0)).astype(np.uint8)[..., ::-1], None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST) for v in V]; e = t[1].copy(); cv2.drawContours(e, cv2.findContours(cv2.resize((np.asarray(mm[s]) > 0).astype(np.uint8), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1)
    r = np.hstack([np.pad(v, ((0, 2), (0, 3), (0, 0))) for v in (*t, e)]); b = np.zeros((15, r.shape[1], 3), np.uint8); cv2.putText(b, f'{x},{y}: cure | trial | new master alone | edge (mask over 0)', (2, 11), 0, .38, (255, 255, 255), 1, cv2.LINE_AA); rows.append(np.vstack([b, r]))
if len(rows) % 2: rows.append(rows[-1] * 0)
cv2.imwrite(out, np.vstack([np.hstack([rows[i], np.zeros((len(rows[0]), 10, 3), np.uint8), rows[i + 1]]) for i in range(0, len(rows), 2)]))
