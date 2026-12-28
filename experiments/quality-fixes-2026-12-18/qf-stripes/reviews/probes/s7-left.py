from base import *
F = [T._Read(f) for f in (NEW, CAND)]; on = T._Read(ON); rows = []
for x, y in ((3732, 1572), (4764, 3068), (3132, 2676), (3772, 4292), (2540, 4316), (2180, 4508), (2988, 2844), (2132, 5300)):
    v = [np.float32(f.cut(x - 24, y - 24, 48, 48)) / 257 for f in F]; o = np.sqrt(np.maximum(np.float32(on.cut(x - 44 - 24, y + 181 - 24, 48, 48)), 0)); v.append(o * (v[0].mean() / o.mean()))
    t = np.hstack([np.pad(np.uint8(np.clip(q, 0, 255)).repeat(5, 0).repeat(5, 1), ((16, 2), (1, 1), (0, 0))) for q in v]); cv2.putText(t, f'{x},{y} newer | candidate | second render', (3, 12), 0, .42, (255,) * 3, 1); rows.append(t)
cv2.imwrite(str(R / 'out/s7.png'), np.vstack([np.hstack(rows[i:i + 2]) for i in range(0, 8, 2)])[..., ::-1])
