"""The check, second half: the plane in the picture's colours (the reviewer's matrix), and the finished picture."""
import cv2
from common import *

M = np.load('G:/strehl-work/qf-review-joinblack/r4/matrix-dragonfly.npy')
print('matrix', M.shape, np.round(M, 2).tolist())
p = Piece(opened('dragonfly'), *WING, 120, {102})
pl = p.planes[0]
x0, y0, _, _ = corner(opened('dragonfly'))
i, j = p.where(0, 0)[1] - y0, p.where(0, 0)[0] - x0
up = lambda f: np.array(np.rot90(np.load(f, mmap_mode='r'))[i:i + p.shape[0], j:j + p.shape[1]])
A = {'plane, sensor': pl, 'plane, picture': pl @ M.astype('f4') if M.shape == (3, 3) else pl, 'finished today': up('G:/strehl-work/qf-glintrule/fin/dragonfly/today.npy') * 14848}
g4 = lambda a: cv2.GaussianBlur(a, (0, 0), 1.) - cv2.GaussianBlur(a, (0, 0), 4.)
px, py = p.where(0, 0)
for name, a in A.items():
    for side in (32, 48, 60, 64, 80, 120, 180):
        b = np.stack([g4(np.ascontiguousarray(a[..., c])) for c in range(3)], -1)[3570 - py - side // 2:3570 - py + side // 2, 2960 - px - side // 2:2960 - px + side // 2]
        print('%-15s side %3d  R G B robust %s | std G %.1f | all three together robust %.1f' % (name, side, ' '.join('%.1f' % fine(b[..., c]) for c in range(3)), b[..., 1].std(), fine(b)))
