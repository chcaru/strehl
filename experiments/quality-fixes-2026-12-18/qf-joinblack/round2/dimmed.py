"""Line G on the 64 glints that round 1 dimmed (the review's 0.55 and 0.29 are of these), and the dark specks inside glints by round 1's count: under a quarter of the 5 x 5's middle, that middle over 1,000 DN.
    python -B dimmed.py <name>=<engine:window> ...          the second arm is round 1, which must fail"""
from scipy import ndimage as nd

from merge import *
from mine import guard
import win

guard(6)
A = {}
for a in sys.argv[1:]:
    k, f = a.split('=')
    v = engine(f[7:])
    A[k] = np.empty((2 * v.shape[1], 2 * v.shape[2], 3), '<f4')
    for p, (dx, dy, c) in zip(v, win.SITES):
        A[k][dy::2, dx::2, c] = p
P = np.load('G:/strehl-work/qf-review-joinblack/glints-mend.npy')


def tops(im):
    return np.array([nd.uniform_filter(im[i - 20:i + 20, j - 20:j + 20, 1], 3)[14:26, 14:26].max() for i, j, _ in P])


sharp = np.zeros(len(P))
for q, p in win.planes('mend', only=set(P[:, 2].tolist())):
    m = P[:, 2] == q
    sharp[m] = tops(p)[m]
T = {k: tops(v) for k, v in A.items()}
a, b = list(T.values())[:2]
dim = b < .9 * a
print(dim.sum(), 'glints that round 1 dims')
for k, v in A.items():
    specks = []
    for c in range(3):
        m = nd.median_filter(v[..., c], 5)
        specks.append(int(((v[..., c] < m / 4) & (m > 1000))[300:-300, 300:-300].sum()))
    print('%-8s top over the sharp one, middle: those %.2f, all %.2f | dark specks inside glints, R G B' % (k, np.median((T[k] / sharp)[dim]), np.median(T[k] / sharp)), specks)
print('peak %.2f' % guard.peak)
