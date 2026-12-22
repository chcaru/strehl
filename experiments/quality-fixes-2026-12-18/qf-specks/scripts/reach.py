"""qf-specks: what each one-shot speck leaves in the master and in the finished picture.

    python -I reach.py <picture> <dots csv's -specks.npy> <out txt>

For every speck of the scan (one shot of a group, placed by the render's own map): the largest rise of any channel
within 2 px of its place over the median of the ring 6 to 9 px out, in the linear master and in the finished full-size
picture (nits); the same at 24 px to the right and 17 down, the chance reading. Its surroundings: ground (exactly black
over half of 121 px), or the animal by the picture's own light there. On the animal a speck passes for a glint: the
number of separate points at least as bright over their own ring, within 300 px, is counted beside it."""
import sys
import cv2
import numpy as np
import tifffile
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pic
import sp

name, spk, out = sys.argv[1:4]
S = np.load(spk)
C = pic.CFG[name]
M = tifffile.imread(C['master'])[..., :3].astype(np.float32)
A = pic.nits(C['hdr'])
black = cv2.blur((A.max(2) == 0).astype(np.float32), (121, 121))
L = []


def say(s):
    L.append(s)
    print(s, flush=True)


yy, xx = np.mgrid[-9:10, -9:10]
rr = np.hypot(yy, xx)
core, ring = rr <= 2.3, (rr >= 6) & (rr <= 9)


def rise(img, x, y):
    x, y = int(round(x)), int(round(y))
    if not (12 < x < sp.W - 12 and 12 < y < sp.H - 12):
        return np.nan, np.nan, -1
    c = img[y - 9:y + 10, x - 9:x + 10]
    m = np.median(c[ring], 0)
    d = c[core].max(0) - m
    return d.max(), m.max(), int(np.argmax(d))


def peaks(x, y, r=300):
    x, y = int(round(x)), int(round(y))
    c = A[max(y - r, 0):y + r, max(x - r, 0):x + r].max(2)
    d = c - cv2.medianBlur(c, 5) if False else c - cv2.blur(c, (15, 15))
    p = (d == cv2.dilate(d, np.ones((7, 7)))) & (d > 0)
    return np.sort(d[p])[::-1]


S = S[S[:, 5] >= 40]
R = []
for s in S:
    X, Y = s[-2:]
    m, mb, mc = rise(M, X, Y)
    n, nb, nc = rise(A, X, Y)
    m0, _, _ = rise(M, X + 24, Y + 17)
    n0, _, _ = rise(A, X + 24, Y + 17)
    g = black[int(np.clip(round(Y), 0, sp.H - 1)), int(np.clip(round(X), 0, sp.W - 1))]
    R.append((m, mb, n, nb, m0, n0, g, mc))
R = np.array(R)
ok = np.isfinite(R[:, 0])
S, R = S[ok], R[ok]
np.save(out.replace('.txt', '.npy'), np.c_[S, R])
col = sp.colour(S[:, 2].astype(int), S[:, 3].astype(int))
gnd = R[:, 6] >= .5
say('%s: %d specks over 40 DN placed; %d on the ground, %d on the animal' % (name, len(S), gnd.sum(), (~gnd).sum()))
for where, w in (('ground', gnd), ('animal', ~gnd)):
    for lo, hi in ((40, 129), (129, 400), (400, 1000), (1000, 1e6)):
        for c, cn in enumerate(('red', 'green', 'blue')):
            q = w & (S[:, 5] >= lo) & (S[:, 5] < hi) & (col == c)
            if q.any():
                say('  %-6s %4d DN and more, %-5s %4d: rise in the master, DN of the base exposure: median %8.2f, 90 %% %8.2f (beside it %.2f, %.2f); in the picture, nits: median %.3f, 90 %% %.3f, most %.3f (beside it %.3f, %.3f); over 0.1 nits %d' % (
                    where, lo, cn, q.sum(), np.median(R[q, 0]) * 15871, np.percentile(R[q, 0], 90) * 15871, np.median(R[q, 4]) * 15871, np.percentile(R[q, 4], 90) * 15871,
                    np.median(R[q, 2]), np.percentile(R[q, 2], 90), R[q, 2].max(), np.median(R[q, 5]), np.percentile(R[q, 5], 90), (R[q, 2] > .1).sum()))
say('  the strongest on the animal, by the shot\'s own DN: place in the picture, rise, points as bright within 300 px')
for i in np.argsort(-S[:, 5] * ~gnd)[:15]:
    if gnd[i]:
        continue
    p = peaks(S[i, -2], S[i, -1])
    say('    plane %d shot %d (%d, %d) %s %5.0f DN -> (%d, %d): %.3f nits over %.3f; %d points as bright, the brightest near %.1f' % (
        S[i, 0], S[i, 1] + 1, S[i, 2], S[i, 3], ('red', 'green', 'blue')[col[i]], S[i, 5], round(S[i, -2]), round(S[i, -1]), R[i, 2], R[i, 3], (p >= max(R[i, 2], 1e-6)).sum(), p[0] if len(p) else 0))
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
