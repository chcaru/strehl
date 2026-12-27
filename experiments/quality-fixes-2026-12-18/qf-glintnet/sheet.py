"""Native crops of a numpy trial, doubled three times.     python sheet.py <window> <x> <y> <half> <stops> <file.jpg> arm arm ...
Reads cause-<window>-<x>-<y>.npz. The first column is the single shot that is sharpest in the middle 24 px."""
from common import *

if __name__ == '__main__':
    name, x, y, h, st, to = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
    z = np.load(OUT / f'cause-{name}-{x}-{y}.npz'); a, b = z['corner']; W = opened(name); X, Y = W.where(0, 0)
    c = np.s_[y - Y - h:y - Y + h, x - X - h:x - X + h]; e = []
    for k in range(len(W.frames)):
        p, v = W._both(k); g = p[c][h - 24:h + 24, h - 24:h + 24, 1]; e.append(((g - cv2.GaussianBlur(g, (0, 0), 1.5))**2).mean() / np.maximum(v[c][h - 24:h + 24, h - 24:h + 24], 1).mean())
    k = int(np.argmax(e)); cells = [W.planes[k][c]]; t = ['shot %d' % W.numbers[k]]
    for n in sys.argv[7:]: cells.append(z[n][y - b - h:y - b + h, x - a - h:x - a + h]); t.append(n)
    out = net.mat.row([net.mat.show(linear(q, name), st) for q in cells], t, 3)
    cv2.imwrite(to, out[..., ::-1], [1, 92]); print(to, out.shape)
