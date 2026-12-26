"""What the planes do at the places that stay in both arms: at the place itself each
plane's green and red light over 5 px, its fine detail over 9 px over the plane's noise, and the arms.   python -B mine.py nexts <subject>"""
import cv2
from common import *
from folds import inner, load
name = sys.argv[1]
P = {'dragonfly': {(2212, 4552): 64, (3163, 5371): 73, (2797, 3015): 85}, 'beetle': {(3759, 3168): 100}}[name]
w = inner(name)
X, Y = w.where(0, 0)
for (x, y), k in P.items():
    cut = lambda a: np.ascontiguousarray(a[y - Y - 40:y - Y + 40, x - X - 40:x - X + 40], dtype=np.float32)
    soft = lambda a: cv2.GaussianBlur(a, (0, 0), 2.)
    p = np.stack([cut(w.planes[i]) for i in range(len(w.frames))])
    v = np.stack([cut(w.variance[i]) for i in range(len(w.frames))])
    i = w.numbers.index(k)
    A = {a: soft(cut(load(name, a))) for a in ('today', 'haze', 'haze from 1', 'reviewed', 'pits from 1')}
    s = np.stack([soft(q) for q in p])
    r = q = 40
    line = s[:, r, q]
    fine = np.stack([(cv2.GaussianBlur(a[..., 1], (0, 0), .8) - cv2.GaussianBlur(a[..., 1], (0, 0), 3.))[r - 4:r + 5, q - 4:q + 5].std() for a in p]) / np.sqrt(v[:, r - 4:r + 5, q - 4:q + 5].mean((1, 2)))
    print('%s %d,%d, sharp plane %d' % (name, x, y, k))
    print('   sharp plane %s |' % line[i].round(0), ' | '.join('%s %s' % (a, t[r, q].round(0)) for a, t in A.items()))
    print('   range of the planes: green %.0f (plane %d) to %.0f (plane %d); detail most at planes %s' % (line[:, 1].min(), w.numbers[line[:, 1].argmin()], line[:, 1].max(), w.numbers[line[:, 1].argmax()], [w.numbers[j] for j in np.argsort(-fine)[:6]]))
    for j in range(0, len(line), 4):
        print('   %3d red %6.0f green %6.0f detail %.2f' % (w.numbers[j], line[j, 0], line[j, 1], fine[j]), end='\n' if j % 12 == 8 else ' ;')
    print()
