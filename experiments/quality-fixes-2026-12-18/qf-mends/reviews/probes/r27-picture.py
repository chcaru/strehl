"""For the root: the specks that lost light, the five places where a mend stops in the middle of what it mends, and good mends. Newer final | candidate | the shot through the finish."""
from base import *
N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); Q = [(3184, 1486, 12, '1 a real green speck, 39 to 27'), (3166, 1486, 12, '1b a faint one, 15 to 11'), (3642, 2225, 12, '1c green 22 to 17'), (3413, 2201, 20, '2 a cut border'), (3411, 2519, 20, '3 half a smear left'), (3839, 2653, 20, '4 a red band cut off'), (2289, 2763, 20, '5 a red patch cut off'), (2087, 3180, 20, '6 a red patch cut off'), (4193, 4991, 26, '7 a good mend'), (4268, 4908, 26, '8 a good mend')]; t = []
for x, y, h, s in Q:
    k = 312 // (2 * h + 1); g = [cv2.resize((np.asarray(v[y - Y - h:y - Y + h + 1, x - h:x + h + 1]) >> 8).astype(np.uint8), (312, 312), interpolation=cv2.INTER_NEAREST) for v in (N, C, S)]; g = np.hstack([np.pad(q, ((26, 4), (2, 2), (0, 0))) for q in g]); cv2.putText(g, f'{s}   {x},{y}', (6, 18), 0, .5, (255,) * 3, 1, cv2.LINE_AA); t.append(g)
top = np.zeros((30, t[0].shape[1] * 2, 3), np.uint8); cv2.putText(top, 'newer final | candidate | the sharp shot through the same finish', (6, 21), 0, .6, (255,) * 3, 1, cv2.LINE_AA); (R / 'for-the-root').mkdir(exist_ok=True); cv2.imwrite(str(R / 'for-the-root/speck-and-borders.png'), np.vstack([top] + [np.hstack(t[i:i + 2]) for i in range(0, len(t), 2)])[..., ::-1])
c = np.float32
for x, y in ((3184, 1486),): print([[int(np.asarray(v[y - Y - 1:y - Y + 2, x - 1:x + 2, 1]).max() // 257)] for v in (N, C, S)])
