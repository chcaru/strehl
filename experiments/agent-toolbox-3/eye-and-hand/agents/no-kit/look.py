"""look.py out.png x0 y0 w h ev [src] [outw]: crop viewer. Coordinates in MASTER px; src half|full|a png/npy path."""
import numpy as np, cv2, sys, os
cv2.setNumThreads(1)
D = os.path.dirname(os.path.abspath(__file__)) + '/'


def enc(x):
    x = np.clip(x, 0, 1)
    return np.where(x < .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055)


def shoulder(x):          # luminance-ish shoulder on max channel, hue kept
    m = np.maximum(x.max(-1, keepdims=True), 1e-6)
    return x * (np.where(m < .5, m, .5 + .5 * (1 - np.exp(-(m - .5) / .5))) / m)


if __name__ == '__main__':
    a = sys.argv
    x, y, w, h = map(int, a[2:6]); ev = float(a[6])
    m = np.load(D + 'master.npy', mmap_mode='r')
    c = np.array(m[y:y + h, x:x + w])
    ow = int(a[7]) if len(a) > 7 else 1500
    s = ow / w
    if s < 1: c = cv2.resize(c, (ow, round(h * s)), interpolation=cv2.INTER_AREA)
    elif s > 1: c = cv2.resize(c, (ow, round(h * s)), interpolation=cv2.INTER_NEAREST)
    c = shoulder(np.maximum(c * 2 ** ev, 0))
    cv2.imwrite(D + a[1], (enc(c)[..., ::-1] * 255 + .5).astype(np.uint8))
