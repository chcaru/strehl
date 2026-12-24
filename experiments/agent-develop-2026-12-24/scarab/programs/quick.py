"""quick.py: the three pictures at a third (C at half) beside the bar, straight from the settings in finals.py."""
import cv2, numpy as np
import finals, form, hands
from light import *
bar = cv2.imread(D + 'out/scarab-bar-2400.jpg'); M = Master(third=True); K = Master(light='up-clean.npy')
a, b = (show(M.whole(finals.A, step=256)), show(M.whole(finals.B, form.gain(), step=256))); h = lambda i: cv2.resize(i, (880, 1320), interpolation=cv2.INTER_AREA)[60:1270]
cv2.imwrite(D + 'look/quick.jpg', np.hstack([cv2.resize(bar, (886, 1210), interpolation=cv2.INTER_AREA), h(a), h(b)]), [1, 93])
y0, y1, x0, x1 = hands.PORTRAIT; g = form.fall(); o = np.vstack([K.window(y, min(y + 400, y1), x0, x1, finals.C, g) for y in range(y0, y1, 400)])
cv2.imwrite(D + 'look/quick-c.jpg', cv2.resize(show(o), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), [1, 92])
