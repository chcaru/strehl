"""Seams: along the border of every part the step across it (mean of the 2 px within less the 2 px without, by colour) in the candidate, less the same step in the newer final and in the
shot through the finish. A step the newer had not is a seam if the shot has not got it either; `shots-whole` shares the mask, so the raw step of the drawing cannot tell, and the worst are looked at."""
from base import *
N, C = pic('newer'), pic('candidate'); who, mends = parts(); out = []
for i, m in enumerate(mends):
    j, k = np.nonzero(who == i); s = np.s_[max(j.min() - 6, 0):j.max() + 7, max(k.min() - 6, 0):k.max() + 7]; on = (who[s] == i).astype(np.uint8); a, b = (cv2.GaussianBlur(np.float32(v[s]) / 257, (0, 0), .6) for v in (N, C)); dy = cv2.Sobel(b, cv2.CV_32F, 0, 1, ksize=3) / 8; dx = cv2.Sobel(b, cv2.CV_32F, 1, 0, ksize=3) / 8; ay = cv2.Sobel(a, cv2.CV_32F, 0, 1, ksize=3) / 8; ax = cv2.Sobel(a, cv2.CV_32F, 1, 0, ksize=3) / 8; g = np.hypot(dx, dy).max(2) - np.hypot(ax, ay).max(2); rim = (cv2.dilate(on, np.ones((3, 3), np.uint8)) - cv2.erode(on, np.ones((3, 3), np.uint8))) > 0; n, l, st, mid = cv2.connectedComponentsWithStats((rim & (g > 6)).astype(np.uint8), connectivity=8)
    if n > 1: q = 1 + int(st[1:, 4].argmax()); out.append((int(st[q, 4]), round(float(g[l == q].mean()), 1), int(mid[q][0]) + s[1].start, int(mid[q][1]) + s[0].start + Y, i))
out.sort(reverse=True); print(len(out), 'mends with a new step of 6 a px on the border; px, step, place:', out[:16]); print('runs of 8 px or more:', sum(o[0] >= 8 for o in out)); t = []
for px, st, x, y, i in out[:18]: g = np.hstack([np.pad((np.asarray(v[y - Y - 22:y - Y + 22, x - 22:x + 22]) // 257).astype(np.uint8).repeat(5, 0).repeat(5, 1), ((16, 2), (1, 1), (0, 0))) for v in (N, C)]); cv2.putText(g, f'{x},{y} run {px} px step {st}', (3, 12), 0, .42, (255,) * 3, 1); t.append(g)
cv2.imwrite(str(O / 'r18.png'), np.vstack([np.hstack(t[i:i + 3]) for i in range(0, len(t) // 3 * 3, 3)])[..., ::-1])
