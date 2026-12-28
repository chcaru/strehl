"""The picture as the eye meets it: the whole frame at 1,000 px high (newer | candidate); three 640 px pieces at true size; and line 2's worst px at 6 times (newer, candidate, the part's border)."""
from base import *
N, C = pic('newer'), pic('candidate'); who, mends = parts(); eight = lambda a: (np.asarray(a) >> 8).astype(np.uint8); small = lambda v: cv2.resize(np.concatenate([cv2.resize(eight(v[k:k + 1008]), None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_AREA) for k in range(0, 9072, 1008)]), None, fx=.9, fy=.9, interpolation=cv2.INTER_AREA)
a, b = small(N), small(C); d = np.abs(a.astype(int) - b); print('whole frame, 1/8.9: most', d.max(), 'px over 5 steps', int((d.max(2) > 5).sum()), 'of', d.shape[0] * d.shape[1]); cv2.imwrite(str(O / 'r21-whole.png'), np.hstack([a, b])[..., ::-1])
for n, (x, y) in {'one': (4250, 5000), 'two': (2200, 3250), 'three': (3420, 2300)}.items(): s = np.s_[y - Y - 380:y - Y + 380, x - 380:x + 380]; cv2.imwrite(str(O / f'r21-{n}.png'), np.hstack([eight(N[s]), eight(C[s])])[..., ::-1])
t = []
for x, y in ((3180, 1493), (2128, 3787), (4196, 4991), (3417, 2209), (4296, 4517), (3176, 1489)):
    s = np.s_[y - Y - 18:y - Y + 18, x - 18:x + 18]; e = (who[s] >= 0).astype(np.uint8); m = eight(C[s]).copy(); m[(e - cv2.erode(e, np.ones((3, 3), np.uint8))) > 0] = 255; df = np.where(e[..., None] > 0, 0, np.abs(np.int32(N[s]) - np.int32(C[s])) / 257 * 30); g = np.hstack([np.pad(q.repeat(6, 0).repeat(6, 1), ((16, 2), (1, 1), (0, 0))) for q in (eight(N[s]), eight(C[s]), m, np.uint8(np.clip(df, 0, 255)))]); cv2.putText(g, f'{x},{y} newer | candidate | the part | moved outside x30', (3, 12), 0, .42, (255,) * 3, 1); t.append(g)
cv2.imwrite(str(O / 'r21-beside.png'), np.vstack([np.hstack(t[i:i + 2]) for i in (0, 2, 4)])[..., ::-1])
