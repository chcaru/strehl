"""mask.py: writes what was filled as pictures. Full: the exact pixels, in the upright master's own frame. 2,400 px: red on
the grey animal, in the finished frame, each place widened by 4 px so that it can be seen."""
import numpy as np, cv2
from place import D
from make import frame
y0, y1, x0, x1 = frame(); d = np.load(D + 'drawn.npy'); b = np.load(D + 'body.npy'); H, W = b.shape
im = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); a, e, c, f = max(y0, 0), min(y1, H), max(x0, 0), min(x1, W)
v = im[a - y0:e - y0, c - x0:f - x0]; v[:] = (b[a:e, c:f, None] > 0) * 70; v[cv2.dilate(d[a:e, c:f], np.ones((9, 9), np.uint8)) > 0] = (60, 60, 255)
cv2.imwrite(D + 'out/scarab-filled-mask-2400.png', cv2.resize(im, (round(2400 * im.shape[1] / im.shape[0]), 2400), interpolation=cv2.INTER_AREA))
cv2.imwrite(D + 'out/scarab-filled-mask-full.png', (d > 0).astype(np.uint8) * 255)
print('filled pixels', int((d > 0).sum()), 'places', cv2.connectedComponents((d > 0).astype(np.uint8))[0] - 1)
