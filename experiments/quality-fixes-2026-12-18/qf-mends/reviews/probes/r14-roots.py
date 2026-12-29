"""The two hair roots, 40 px at 8 times: newer, candidate, the shot through the finish. And the line's light along the last px."""
from base import *
N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); t = []
for x, y in ((1767, 3143), (1734, 3495)): t.append(np.hstack([np.pad((np.asarray(v[y - Y - 20:y - Y + 20, x - 26:x + 14]) // 257).astype(np.uint8).repeat(8, 0).repeat(8, 1), 2) if False else np.pad((np.asarray(v[y - Y - 20:y - Y + 20, x - 26:x + 14]) // 257).astype(np.uint8).repeat(8, 0).repeat(8, 1), ((2, 2), (2, 2), (0, 0))) for v in (N, C, S)])); print((x, y), *[[int(np.asarray(v[y - Y - 6:y - Y + 7, q]).max() // 257) for q in range(x - 14, x + 8)] for v in (N, C, S)], sep='\n  ')
cv2.imwrite(str(O / 'r14.png'), np.vstack(t)[..., ::-1])
