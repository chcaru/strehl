"""The largest gains in the dark, on the legs: C | K2 | K3, his exposure and 2 stops up.   python -B legs.py"""
from pics import *
R = [(1845, 7985), (1834, 7930), (3432, 8691), (4118, 7922), (1811, 7661), (3466, 8679)]; cells = []
for x, y in R:
    im = np.hstack([np.pad(cut(a, t, x, y).repeat(2, 0).repeat(2, 1), ((0, 4), (0, 4), (0, 0))) for t in 'nb' for a in ARMS]); cv2.putText(im, '%d,%d' % (x, y), (6, 16), 0, .5, (255, 255, 0), 1, 16); cells.append(im)
cv2.imwrite(str(O / 'legs.png'), np.vstack(cells)[..., ::-1])
