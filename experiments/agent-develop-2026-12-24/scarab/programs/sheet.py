"""sheet.py OUT.jpg COLUMNS WIDTH [turn] FILE ...: finished pictures side by side with their names. turn: quarter turn, head up."""
import cv2, numpy as np, sys, os
a = sys.argv; out, col, w = a[1], int(a[2]), int(a[3]); f = a[4:]; turn = f[0] == 'turn'; f = f[1:] if turn else f
r = []
for n in f:
    i = cv2.imread(n)
    if turn: i = np.rot90(i, 1).copy()
    i = cv2.resize(i, (w, round(i.shape[0] * w / i.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.putText(i, os.path.splitext(os.path.basename(n))[0], (10, 28), 0, .7, (255, 255, 255), 1, cv2.LINE_AA); r.append(i)
h = max(i.shape[0] for i in r); r = [cv2.copyMakeBorder(i, 0, h - i.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=(60, 60, 60)) for i in r]
while len(r) % col: r.append(np.zeros_like(r[0]))
cv2.imwrite(out, np.vstack([np.hstack(r[k:k + col]) for k in range(0, len(r), col)]), [1, 92])
